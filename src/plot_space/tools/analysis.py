from plot_space.tools.tool_register import get_tool_registry, Context
from plot_space.plot_space_engine import AnalysisData
from plot_space.utils import configure_logger

logger = configure_logger(__file__)
tool_registry = get_tool_registry()

def get_data_info(context: Context):
    """
    Returns an async function that provides a human-readable summary of the loaded dataset.
    """
    async def _get_data_info():
        try:
            info = AnalysisData.get_info(context.plot_space_engine)

            # Expecting info to be dict-like. Format into readable text:
            msg_lines = ["📊 **Dataset Information**"]
            msg_lines.append(info.to_string())
            logger.info(info)

            return "\n".join(msg_lines)

        except Exception as e:
            logger.exception("Error retrieving dataset info")
            return f"⚠️ Error retrieving dataset information:\n{e}"

    return _get_data_info


tool_registry.register_tool(
    name="get_data_info",
    desc="Returns a readable summary of the uploaded dataset (columns, data types, rows, etc).",
    func=get_data_info
)


def get_columns(context: Context):
    """
    Tool factory for retrieving dataset column names and data types.
    """
    async def _get_columns():
        try:
            cols =  AnalysisData.get_columns(context.plot_space_engine)  # returns dict: {column: dtype}

            if not cols:
                return "⚠️ No dataset is loaded."

            msg = ["📌 **Columns and Data Types:**"]
            for col, dtype in cols.items():
                msg.append(f"- **{col}**: {dtype}")

            return "\n".join(msg)

        except Exception as e:
            logger.exception("Error retrieving columns")
            return f"⚠️ Error retrieving column information:\n{e}"

    return _get_columns


tool_registry.register_tool(
    name="get_columns",
    desc=(
        "Returns a readable list of dataset columns and their data types. "
        "Use this tool before performing any column-level operations."
    ),
    func=get_columns
)



def get_peek_rows(context: Context):
    async def _get_peek_rows() -> str:
        """
        Returns the first 5 rows of the dataset in text form.
        """
        try:
            result = AnalysisData.get_head(context.plot_space_engine)
            logger.info("[get_peek_rows] returned top 5 rows")
            return result
        except Exception as e:
            return f"Error getting preview rows. Reason: {e}"
    return _get_peek_rows


tool_registry.register_tool(
    name="get_peek_rows",
    desc=(
        "Preview the first 5 rows of the dataset.\n"
        "Use this tool when you want to see sample data."
    ),
    func=get_peek_rows
)