"""
implement data store which data can be revert into its prebious state

"""

import pandas as pd
from plot_space.utils import configure_logger
from typing import List
from io import StringIO

logger = configure_logger(__file__)


class CantRevertAnyMore(Exception):
    pass

class DataStore:
    def __init__(self, content:str):
        content = StringIO(content)
        self._data_stack:List[pd.DataFrame] = []
        self._data_stack.append(
            pd.read_csv(content)
        )
        logger.info("data is loaded")
        logger.info(f"{self.get_latest().info()}")

    def add_new_state(self, data:pd.DataFrame):
        """
        add new state in the data stack
        args:
            data : DataFrame
        """
        self._data_stack.append(data)
        logger.info("new data state is added")

    def get_latest(self):
        """
        gets the latest version of the data present in memory

        return:
            DataFrame
        """
        return self._data_stack[-1]
    
    def revert(self):
        """
        its pop the latest version and revert it into previous version
        raises:
            CantRevertAnyMore
        """
        if len(self._data_stack) > 1:
            self._data_stack.pop(-1)
            logger.info("revert to previous state")
            return "done"
        logger.error("can't revert the file any more")
        raise CantRevertAnyMore("the file is inits original version can't revert it any more")
        