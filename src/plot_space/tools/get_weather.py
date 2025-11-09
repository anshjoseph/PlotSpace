from plot_space.tools.tool_register import get_tool_registry

async def get_weather(state: str) -> str:
    """
    Returns the current weather for a given state.
    """
    return f"The current temperature in {state} is 33°C."

get_tool_registry().register_tool(
    name="get_weather",
    des=(
        "Retrieve the weather for a given state. "
        "Use this tool when the user asks about temperature, climate, or weather conditions. "
        "Arguments:\n"
        "  state (string): The state, region, or location name to get weather information for."
    ),
    func=get_weather
)
