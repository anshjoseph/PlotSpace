"""
Tool Regsitery to load all the tools for controlling
"""
from plot_space.utils import thread_safe_function, get_global_lock, configure_logger
from autogen_core.tools import FunctionTool
from typing import List


logger = configure_logger(__file__)

class ToolRegister:
    """
    
    """
    def __init__(self):
        self._tools = list()
    
    def register_tool(self, name:str, des:str, func):
        """
        register functon as tool

        args:
            func : function
            des : description of function
            name : name of function
        """
        self._tools.append(FunctionTool(
            func,
            des,
            name
        ))
        logger.info(f"new tool is added, name : {name}, description : {des}")
    
    def get_tools(self) -> List[FunctionTool]:
        return self._tools

_tool_register = ToolRegister()

@thread_safe_function(get_global_lock())
def get_tool_registry():
    return _tool_register