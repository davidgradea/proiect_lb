"""Core agent orchestration.
The agent coordinates communication between
the conversation context and the language model."""

import json
from concurrent.futures import ThreadPoolExecutor
from embeddings_client import EmbeddingsClient
from config import (
    RAG_TOP_K, RAG_MIN_SIMILARITY, MAX_CONTEXT_TOKENS, KEEP_LAST_TURNS,
    MAX_TOOL_ROUNDS, MODEL_NAME, SUMMARY_MODEL_NAME
)

NO_RESPONSE_FALLBACK = (
    "Nu am putut genera un răspuns pentru asta acum. "
    "Poți reformula întrebarea sau încerca din nou?"
)

SUMMARIZATION_SYSTEM_PROMPT = (
    "Rezumă concis conversația de mai jos dintre un founder și un mentor de startup. "
    "Păstrează cifre, decizii și fapte concrete menționate. Maxim 150 de cuvinte."
)

# Automatic model selection: short messages with no business-y content are
# routed to the small/fast model; anything that looks like a substantive
# startup question goes to the main model.
SIMPLE_MESSAGE_MAX_WORDS = 8

SUBSTANTIVE_KEYWORDS = (
    "piata", "piață", "competitor", "concuren", "finant", "buget", "runway",
    "swot", "strateg", "produs", "marketing", "investi", "cash", "venit",
    "cost", "vanz", "vânz", "client", "afacer", "startup", "lansare",
    "pret", "preț"
)


class Agent:
    def __init__(self, llm_client, context, tools=None):
        self.llm_client = llm_client
        self.context = context
        self.tools = {tool.name: tool for tool in tools} if tools else {}
        self.embeddings_client = EmbeddingsClient()

    def _execute_tool_call(self, tc):
        tool_name = tc["function"]["name"]
        arguments = tc["function"]["arguments"]
        tool_id = tc["id"]

        # Parse arguments if they're a JSON string
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                arguments = {}

        print(f"\n[THINKING] Model wants to call tool: {tool_name}")
        print(f"[THINKING] With arguments: {arguments}")

        tool = self.tools.get(tool_name)
        if tool:
            try:
                result = tool.callback(**arguments)
            except Exception as e:
                print(f"[ERROR] Tool '{tool_name}' failed: {e}")
                result = f"Tool '{tool_name}' failed with an error: {e}"
        else:
            result = f"Tool '{tool_name}' not found"

        print(f"[THINKING] Tool result: {result}\n")

        return {
            "role": "tool",
            "tool_call_id": tool_id,
            "content": str(result)
        }

    def _handle_tool_calls(self, tool_calls):
        if len(tool_calls) == 1:
            return [self._execute_tool_call(tool_calls[0])]

        with ThreadPoolExecutor(max_workers=len(tool_calls)) as executor:
            return list(executor.map(self._execute_tool_call, tool_calls))

    def _enhance_system_prompt_with_search_results(self, user_message):
        """
        Enhance the system prompt with semantically relevant chunks.
        
        Performs semantic search on the user message and adds the most
        relevant chunks to the system prompt for context.
        """
        try:
            # Perform semantic search with configurable parameters
            search_results = self.embeddings_client.semantic_search(
                user_question=user_message,
                top_k=RAG_TOP_K,
                min_similarity=RAG_MIN_SIMILARITY
            )
            
            if search_results:
                # Build context from search results
                relevant_context = "## Relevant Information from Knowledge Base:\n\n"
                for i, result in enumerate(search_results, 1):
                    relevant_context += f"**[{result['document_id']} - Chunk {result['chunk_index']}] (Similarity: {result['similarity']:.2f})**\n"
                    relevant_context += f"{result['content']}\n\n"

                # Rebuild the system prompt as base + this turn's RAG context,
                # rather than appending onto whatever was already there.
                self.context.set_rag_context(relevant_context)

                return True

            # Retrieval found nothing above the similarity threshold.
            # Fallback: proceed without extra context - the agent's identity
            # already instructs it to rely on general expertise and be
            # transparent when no specific procedure/fact applies.
            print("[FALLBACK] No relevant knowledge base results found for this question.")
            self.context.set_rag_context(None)
            return False
        except Exception as e:
            print(f"[FALLBACK] Semantic search unavailable, proceeding without RAG context: {e}")
            return False

    def _flatten_turns(self, turns):
        """Turn raw message dicts from old conversation turns into a plain
        text transcript suitable for a summarization prompt."""
        lines = []
        for turn in turns:
            for message in turn:
                role = message["role"]
                content = message.get("content")

                if role == "user":
                    lines.append(f"Founder: {content}")
                elif role == "assistant":
                    if content:
                        lines.append(f"Mentor: {content}")
                    if message.get("tool_calls"):
                        tool_names = ", ".join(
                            tc["function"]["name"] for tc in message["tool_calls"]
                        )
                        lines.append(f"[Mentor a folosit tool-ul/tool-urile: {tool_names}]")
                elif role == "tool":
                    lines.append(f"[Rezultat tool: {content}]")
        return "\n".join(lines)

    def _compress_context_if_needed(self):
        """If the conversation has grown past MAX_CONTEXT_TOKENS, summarize
        all turns older than the last KEEP_LAST_TURNS into a rolling summary
        message, instead of sending them raw on every request."""
        tokens_before = self.context.total_tokens()
        if tokens_before <= MAX_CONTEXT_TOKENS:
            return

        old_turns = self.context.pop_old_turns(keep_last_n=KEEP_LAST_TURNS)
        if not old_turns:
            return

        print(f"\n[CONTEXT COMPRESSION] Total tokens ({tokens_before}) exceeded MAX_CONTEXT_TOKENS ({MAX_CONTEXT_TOKENS}).")
        print(f"[CONTEXT COMPRESSION] Summarizing {len(old_turns)} old turn(s)...")

        flattened = self._flatten_turns(old_turns)
        previous_summary = self.context.summary or "(niciun rezumat anterior)"

        print(f"[CONTEXT COMPRESSION] Previous summary fed in:\n{previous_summary}\n")
        print(f"[CONTEXT COMPRESSION] Raw transcript being summarized:\n{flattened}\n")

        summarization_messages = [
            {"role": "system", "content": SUMMARIZATION_SYSTEM_PROMPT},
            {"role": "user", "content": (previous_summary + "\n\n" + flattened).strip()}
        ]

        response = self.llm_client.generate_response(summarization_messages, model=SUMMARY_MODEL_NAME)
        new_summary = response["message"].get("content") or self.context.summary or "(fara continut anterior)"

        self.context.set_summary(new_summary)

        tokens_after = self.context.total_tokens()
        print(f"[CONTEXT COMPRESSION] New summary:\n{new_summary}\n")
        print(f"[CONTEXT COMPRESSION] Tokens: {tokens_before} -> {tokens_after} ({len(old_turns)} turn(s) compressed).\n")

    def _select_model(self, user_message):
        """Pick which model handles this message: the small/fast model for
        short, simple messages, the main model for anything that looks like
        a substantive startup question (longer, or mentions business terms)."""
        text = user_message.lower()
        word_count = len(user_message.split())

        looks_substantive = (
            word_count > SIMPLE_MESSAGE_MAX_WORDS
            or any(keyword in text for keyword in SUBSTANTIVE_KEYWORDS)
        )
        return MODEL_NAME if looks_substantive else SUMMARY_MODEL_NAME

    def process_message(self, user_message):
        # Enhance system prompt with relevant search results
        self._enhance_system_prompt_with_search_results(user_message)

        self.context.add_message({
            "role": "user",
            "content": user_message
        })

        self._compress_context_if_needed()

        selected_model = self._select_model(user_message)
        print(f"[MODEL SELECTION] Using '{selected_model}' for this message.")

        message = None
        for round_num in range(MAX_TOOL_ROUNDS):
            response = self.llm_client.generate_response(
                self.context.get_history(),
                tools=list(self.tools.values()),
                model=selected_model
            )
            message = response["message"]
            tool_calls = message.get("tool_calls", [])

            if not tool_calls:
                break

            print(f"[THINKING] Model decided to use {len(tool_calls)} tool(s) (round {round_num + 1}/{MAX_TOOL_ROUNDS}).")
            self.context.add_message(message)

            tool_results = self._handle_tool_calls(tool_calls)
            for result in tool_results:
                self.context.add_message(result)
        else:
            print(f"[WARNING] Reached MAX_TOOL_ROUNDS ({MAX_TOOL_ROUNDS}) without a final answer. Forcing a response without tools.")
            response = self.llm_client.generate_response(self.context.get_history(), model=selected_model)
            message = response["message"]

        content = message.get("content")
        if not content or not content.strip():
            print("[FALLBACK] Model returned an empty response.")
            content = NO_RESPONSE_FALLBACK
            message["content"] = content

        self.context.add_message(message)
        return content
