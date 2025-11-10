"""
Tool Regsitery to load all the tools for controlling
"""
from plot_space.utils import thread_safe_function, get_global_lock, configure_logger
from autogen_core.tools import FunctionTool
from typing import List
from pydantic import BaseModel
from uuid import UUID
from plot_space.plot_space_engine import PlotSpaceEngine

logger = configure_logger(__file__)



# exceptions
class ToolFailToBuild(Exception):
    pass

class Context:
    def __init__(self, session_id:UUID, plot_space_engine:PlotSpaceEngine):
        self.session_id: UUID = session_id
        self.plot_space_engine : PlotSpaceEngine = plot_space_engine

class Tool(BaseModel):
    name : str
    desc : str
    func : object

class ToolRegister:
    def __init__(self):
        self._tools:List[Tool] = list()
    
    def register_tool(self, name:str, desc:str, func: object):
        """
        register functon as tool
        note: function should be a higher order function so that we can pass context to the function at run time and also func has to retrun async function ref
        example:
            def fun(context):
                def fun2(llm args):
                    retrun ....
                return func2
        args:
            name : name of function
            desc : description of function
            func : function
        
        """
        self._tools.append(Tool(
            name=name,
            desc=desc,
            func=func
        ))
        logger.info(f"new tool is added, name : {name}, description : {desc}")
    
    def get_tools(self, context:Context) -> List[FunctionTool]:
        """
        give context to the tool
        """
        tools = []
        for tool in self._tools:
            try:
                tools.append(FunctionTool(
                        name=tool.name,
                        description=tool.desc,
                        func=tool.func(context)
                    ))
            except Exception as e:
                logger.error(f"error while register tool : {tool.name}, {tool.desc}, Error: {e}")
                raise ToolFailToBuild(f"tool {tool.name} is faild to build, error: {e}")

                
        return tools

_tool_register = ToolRegister()

@thread_safe_function(get_global_lock())
def get_tool_registry():
    return _tool_register