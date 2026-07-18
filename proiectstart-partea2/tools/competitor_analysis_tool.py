"""
Competitor Analysis Tool.

This tool generates a competitor analysis summary based on a startup idea,
industry, and a list of competitors.
"""

from .tool import Tool


def competitor_analysis(industry, competitors, strengths=None, weaknesses=None):
    """Generate a simple competitor analysis summary.

    Parameters:
        industry (str): The industry or market segment.
        competitors (str): Comma-separated list of competitor names.
        strengths (str): Optional strengths of the user's idea.
        weaknesses (str): Optional weaknesses of the user's idea.

    Returns:
        str: A competitor analysis overview.
    """
    industry = industry.strip()
    competitor_list = [item.strip() for item in competitors.split(",") if item.strip()]
    strengths_text = strengths.strip() if strengths else None
    weaknesses_text = weaknesses.strip() if weaknesses else None

    summary = [
        f"Competitor analysis for the {industry} industry.",
        f"Identified competitors: {', '.join(competitor_list)}.",
        "Compare their offerings, pricing, and customer focus to discover where you can differentiate."
    ]

    if strengths_text:
        summary.append(f"Your strengths: {strengths_text}.")
    if weaknesses_text:
        summary.append(f"Your weaknesses: {weaknesses_text}.")

    summary.append(
        "Focus on positioning your startup where competitors are weakest and where customer needs are unmet."
    )
    summary.append(
        "Recommended next steps: validate competitor features, identify gaps, and highlight your unique value proposition."
    )

    return " ".join(summary)


competitor_analysis_tool = Tool(
    name="competitor_analysis",
    description=(
        "Generates a competitor analysis summary for a startup by comparing "
        "competitors in the target industry and suggesting where to differentiate."
    ),
    parameters={
        "type": "object",
        "properties": {
            "industry": {
                "type": "string",
                "description": "The industry or market segment, e.g. fintech, health tech, education."
            },
            "competitors": {
                "type": "string",
                "description": "Comma-separated list of competitor names."
            },
            "strengths": {
                "type": "string",
                "description": "Optional: the startup's strengths or advantages."
            },
            "weaknesses": {
                "type": "string",
                "description": "Optional: the startup's weaknesses or risks."
            }
        },
        "required": ["industry", "competitors"]
    },
    callback=competitor_analysis
)