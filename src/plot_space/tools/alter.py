from plot_space.tools.tool_register import get_tool_registry, Context
from plot_space.plot_space_engine.alter_data import AlterData
from plot_space.utils import configure_logger

logger = configure_logger(__file__)
tool_registry = get_tool_registry()


# -----------------------------
# COLUMN ALTER / STRUCTURE TOOLS
# -----------------------------

def change_column_name(context: Context):
    async def _change_column_name(old_name: str, new_name: str):
        try:
            result = AlterData.change_column_name(context.plot_space_engine, old_name, new_name)
            logger.info(f"[change_column_name] {result}")
            return result
        except Exception as e:
            return f"Error: could not rename column '{old_name}'. Reason: {e}"
    return _change_column_name

tool_registry.register_tool(
    name="change_column_name",
    desc="Rename a column.\nArgs:\n  old_name (str)\n  new_name (str)",
    func=change_column_name
)


def drop_column(context: Context):
    async def _drop_column(col_name: str):
        try:
            result = AlterData.drop_column(context.plot_space_engine, col_name)
            logger.info(f"[drop_column] {result}")
            return result
        except Exception as e:
            return f"Error: could not drop column '{col_name}'. Reason: {e}"
    return _drop_column

tool_registry.register_tool(
    name="drop_column",
    desc="Drop a column.\nArgs:\n  col_name (str)",
    func=drop_column
)


def reorder_columns(context: Context):
    async def _reorder_columns(new_order: list):
        try:
            result = AlterData.reorder_columns(context.plot_space_engine, new_order)
            logger.info(f"[reorder_columns] {result}")
            return result
        except Exception as e:
            return f"Error: invalid reorder request. Reason: {e}"
    return _reorder_columns

tool_registry.register_tool(
    name="reorder_columns",
    desc="Reorder dataset columns.\nArgs:\n  new_order (list[str])",
    func=reorder_columns
)


def select_columns(context: Context):
    async def _select_columns(columns: list):
        try:
            result = AlterData.select_columns(context.plot_space_engine, columns)
            logger.info(f"[select_columns] {result}")
            return result
        except Exception as e:
            return f"Error: could not select specified columns. Reason: {e}"
    return _select_columns

tool_registry.register_tool(
    name="select_columns",
    desc="Keep only the given columns.\nArgs:\n  columns (list[str])",
    func=select_columns
)


# -----------------------------
# TRANSFORMATION TOOLS
# -----------------------------

def min_max_scale(context: Context):
    async def _min_max_scale(col_name: str):
        try:
            result = AlterData.min_max_scale(context.plot_space_engine, col_name)
            logger.info(f"[min_max_scale] {result}")
            return result
        except Exception as e:
            return f"Error scaling column '{col_name}' using Min-Max. Reason: {e}"
    return _min_max_scale

tool_registry.register_tool(
    name="min_max_scale",
    desc="Apply Min-Max scaling to a column.\nArgs:\n  col_name (str)",
    func=min_max_scale
)


def standard_scale(context: Context):
    async def _standard_scale(col_name: str):
        try:
            result = AlterData.standard_scale(context.plot_space_engine, col_name)
            logger.info(f"[standard_scale] {result}")
            return result
        except Exception as e:
            return f"Error applying Standard Scaling to '{col_name}'. Reason: {e}"
    return _standard_scale

tool_registry.register_tool(
    name="standard_scale",
    desc="Apply Standard (Z-score) scaling.\nArgs:\n  col_name (str)",
    func=standard_scale
)


def log_scale(context: Context):
    async def _log_scale(col_name: str):
        try:
            result = AlterData.log_scale(context.plot_space_engine, col_name)
            logger.info(f"[log_scale] {result}")
            return result
        except Exception as e:
            return f"Error applying Log scaling to '{col_name}'. Reason: {e}"
    return _log_scale

tool_registry.register_tool(
    name="log_scale",
    desc="Apply Log scaling to a column.\nArgs:\n  col_name (str)",
    func=log_scale
)


def normalize_column(context: Context):
    async def _normalize_column(col_name: str):
        try:
            result = AlterData.normalize_column(context.plot_space_engine, col_name)
            logger.info(f"[normalize_column] {result}")
            return result
        except Exception as e:
            return f"Error normalizing column '{col_name}'. Reason: {e}"
    return _normalize_column

tool_registry.register_tool(
    name="normalize_column",
    desc="Normalize column to unit length.\nArgs:\n  col_name (str)",
    func=normalize_column
)


def scale_multiple_columns(context: Context):
    async def _scale_multiple_columns(columns: list):
        try:
            result = AlterData.scale_multiple_columns(context.plot_space_engine, columns)
            logger.info(f"[scale_multiple_columns] {result}")
            return result
        except Exception as e:
            return f"Error scaling multiple columns. Reason: {e}"
    return _scale_multiple_columns

tool_registry.register_tool(
    name="scale_multiple_columns",
    desc="Apply Z-score scaling to multiple columns.\nArgs:\n  columns (list[str])",
    func=scale_multiple_columns
)


# -----------------------------
# DATA VERSION RESTORE TOOL
# -----------------------------

def revert_previous_version(context: Context):
    async def _revert_previous_version():
        try:
            result = context.plot_space_engine.revert()
            logger.info(f"[revert_previous_version] {result}")
            return result
        except Exception as e:
            return f"Error reverting to previous version. Reason: {e}"
    return _revert_previous_version

tool_registry.register_tool(
    name="revert_previous_version",
    desc="Revert dataset to its previous version.",
    func=revert_previous_version
)
