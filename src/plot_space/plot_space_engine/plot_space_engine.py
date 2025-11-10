"""
implements all the data manuplication and ploting and machine learning
"""



from plot_space.plot_space_engine.data_store import DataStore
from plot_space.utils import configure_logger
import pandas as pd


logger = configure_logger(__file__)

class PlotSpaceEngine:
    def __init__(self, content:str):
        self._data_store = DataStore(content)
    
    def revert(self) -> str:
        self._data_store.revert()
        return "revet successful"