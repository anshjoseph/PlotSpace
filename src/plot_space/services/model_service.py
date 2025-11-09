"""
implements a builder class which create new instance of model with server config or with given config
"""

from plot_space.config import get_config, ConfigNotPresentException
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_core.models import ModelInfo, ModelFamily
from plot_space.utils import configure_logger

# logger setup
logger = configure_logger(__file__)

class ModelService:
    """
    this class create model using the config

    """
    @staticmethod
    def build_from_config():
        """
        build model from config
        Retrun:
            OpenAIChatCompletionClient
        Raises:
            ConfigNotPresentException
        """
    
        config = get_config()
        return ModelService.builder(
            model=config.model_name,
            base_url=config.base_url,
            api_key=config.api_key
        )


    @staticmethod
    def builder(model:str, base_url:str, api_key:str):
        """
        build the model

        args:
            model : name of the model
            base_url : url where openai endpoint is aviable
            api_key : access key for endpoint
        return:
            OpenAIChatCompletionClient
        """
        return OpenAIChatCompletionClient(
            model=model,
            base_url=base_url,
            api_key=api_key,
            model_info=ModelInfo(
                vision=False,
                function_calling=True,
                structured_output=False,
                multiple_system_messages=False,
                json_output=False,
                family=ModelFamily.ANY
            )
        )