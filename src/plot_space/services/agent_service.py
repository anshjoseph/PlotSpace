"""
implementation of agent withh all tools, memory and controls
"""


from plot_space.services.model_service import ModelService
from autogen_core.memory import ListMemory
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.base import TaskResult
from plot_space.tools import get_tool_registry, ToolRegister, Context
from plot_space.plot_space_engine import PlotSpaceEngine
from uuid import UUID



system_message = """
You are a Data Analysis AI. 
The dataset is already loaded and accessible only through tools.

Rules:
- If the user's request requires dataset knowledge (columns, values, statistics), YOU MUST call a tool.
- Do not infer or assume any data details without using a tool.
- If unsure which tool to call, ask the user for clarification. 
- Keep explanations short and factual.

Your goal: Accurately analyze data with the available tools. No assumptions.
"""

class AgentService:
    def __init__(self, session_id:UUID, content:str):
        self.plot_space_engine:PlotSpaceEngine = PlotSpaceEngine(content)
        self.context:Context = Context(
            session_id,
            self.plot_space_engine
        )
        self._memory = ListMemory("memory")
        self._tools: ToolRegister = get_tool_registry()
        self._model = ModelService.build_from_config()
        self._agent = AssistantAgent(
            name="assistent",
            model_client=self._model,
            tools=self._tools.get_tools(self.context),
            reflect_on_tool_use=True,
            memory=[self._memory],
            system_message=system_message
        )
    async def chat(self, message:str):
        """
        it is a interface with agent
        args:
            message : user input text
        return:
            BaseChatMessage
        """
        async for result in self._agent.run_stream(task=message):
            if type(result) == TaskResult:
                return result.messages[-1]
    async def get_memory(self):
        """
        get memory fo the agent
        return:
            ListMemory
        """
        return self._memory
    
    async def cleanup(self):
        """
        cleanp up the agent after work
        """
        await self._model.close()

