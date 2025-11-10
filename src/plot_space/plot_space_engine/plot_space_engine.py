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
    
    def get_info(self) -> pd.DataFrame:
        """
        gets basic information about the data
        return:
            Dataframe
        """
        return self._data_store.get_latest().describe()
    
    def get_columns(self) -> pd.Index:
        """
        get colums
        return:
            Index[str]
        """
        return self._data_store.get_latest().columns

    
