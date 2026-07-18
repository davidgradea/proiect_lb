"""
Market Analysis Tool.

This tool provides a simple market overview for a given industry,
customer segment, geographic region, and competitor set.
"""

from .tool import Tool


def market_analysis(industry, target_audience, region="Global", competitors=None):
    """Generate a simple market analysis summary.

    Parameters:
        industry (str): The industry or market segment.
        target_audience (str): The target customer profile.
        region (str): The geographic region. Defaults to "Global".
        competitors (str): Optional comma-separated competitor names.

    Returns:
        str: A market analysis summary.
    """
    industry = industry.strip()
    target_audience = target_audience.strip()
    region = region.strip() if region else "Global"
    competitor_list = []

    if competitors:
        competitor_list = [item.strip() for item in competitors.split(",") if item.strip()]

    summary = [
        f"Market analysis for the {industry} industry in {region}.",
        f"Target audience: {target_audience}.",
        "Potential opportunities include identifying unmet customer needs, differentiating via product/positioning, and serving underserved segments."
    ]

    if competitor_list:
        summary.append(
            f"Key competitors to watch: {', '.join(competitor_list)}."
        )
        summary.append(
            "Evaluate their strengths and weaknesses to find a strategic niche or competitive advantage."
        )
    else:
        summary.append(
            "No direct competitors were provided, so focus on validating customer demand and product-market fit."
        )

    summary.append(
        "Recommended next steps: validate the target audience, estimate market size, and test the value proposition with early adopters."
    )

    return " ".join(summary)


market_analysis_tool = Tool(
    name="market_analysis",
    description=(
        "Generates a market overview for a startup idea based on industry, "
        "target audience, geographic region, and competitor context."
    ),
    parameters={
        "type": "object",
        "properties": {
            "industry": {
                "type": "string",
                "description": "The industry or market segment, e.g. fintech, health tech, education."
            },
            "target_audience": {
                "type": "string",
                "description": "The primary customer segment, e.g. young professionals, small businesses, students."
            },
            "region": {
                "type": "string",
                "description": "The geographic region for the market analysis, e.g. Europe, Latin America, Global.",
            },
            "competitors": {
                "type": "string",
                "description": "Optional comma-separated list of key competitors."
            }
        },
        "required": ["industry", "target_audience"]
    },
    callback=market_analysis
)