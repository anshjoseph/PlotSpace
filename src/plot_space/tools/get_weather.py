from plot_space.tools.tool_register import get_tool_registry, Context
from plot_space.utils import configure_logger

logger = configure_logger(__file__)


def get_weather(context:Context):
    async def _get_weather(state: str) -> str:
        """
        Returns the current weather for a given state.
        """
        logger.info(f"session id : {context.session_id}")
        return f"The current temperature in {state} is 33°C."
    return _get_weather
get_tool_registry().register_tool(
    name="get_weather",
    desc=(
        "Retrieve the weather for a given state. "
        "Use this tool when the user asks about temperature, climate, or weather conditions. "
        "Arguments:\n"
        "  state (string): The state, region, or location name to get weather information for."
    ),
    func=get_weather
)
