from plot_space.tools.tool_register import get_tool_registry, Context
from plot_space.utils import configure_logger

logger = configure_logger(__file__)


def get_data_info(context: Context):
    """
    Returns an async function that provides a human-readable summary of the loaded dataset.
    """
    async def _get_data_info():
        try:
            info = context.plot_space_engine.get_info()

            # Expecting info to be dict-like. Format into readable text:
            msg_lines = ["📊 **Dataset Information**"]
            msg_lines.append(info.to_string())
            logger.info(info)

            return "\n".join(msg_lines)

        except Exception as e:
            logger.exception("Error retrieving dataset info")
            return f"⚠️ Error retrieving dataset information:\n{e}"

    return _get_data_info


get_tool_registry().register_tool(
    name="get_data_info",
    desc="Returns a readable summary of the uploaded dataset (columns, data types, rows, etc).",
    func=get_data_info
)
