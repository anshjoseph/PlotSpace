"""
loads the config from enviroment variables
"""
from pydantic import BaseModel
from dotenv import load_dotenv
import os
from threading import Lock
from plot_space.utils import get_global_lock, thread_safe_function, configure_logger

# setup logging
logger = configure_logger(__file__)

# load variables from .env file
load_dotenv(".env")


# expections
class ConfigNotPresentException(Exception):
    pass





class Config(BaseModel):
    """
    args:
        model_name: name of model you going to use
        base_url: url of the server where your model is hosted
        api_key: access for model access

        db_uri: location where you want to save the application data

        html_src: location of html for ui
    """
    model_name : str
    base_url : str
    api_key : str
    db_uri : str
    html_src : str


_config:Config = None



@thread_safe_function(get_global_lock())
def get_config() -> Config:
    """
    function lazy load the config from .env file

    Raises:
        ConfigNotPresentException: this cause when important config is not set in .env file
    """
    global _config
    if _config == None:
        try:
            _config = Config(
                model_name=os.environ["MODEL_NAME"],
                base_url=os.environ["BASE_URL"],
                api_key=os.environ["KEY"],
                db_uri=os.environ["db_uri"],
                html_src=os.environ["html_src"]
            )
            logger.info("config is loaded succesfully")
        except KeyError as e:
            logger.error(f"pls check the config some value were missing, Error : {e}")
            raise ConfigNotPresentException(f"some values were missing in config pls check")
    return _config
    