from plot_space.plot_space_engine.plot_space_engine import PlotSpaceEngine


class AnalysisData:
    @staticmethod
    def get_info(plot_space_engine : PlotSpaceEngine):
        """
        gets basic information about the data
        args:
            plot_space_engine : PlotSpaceEngine
        return:
            Dataframe
        """
        return plot_space_engine._data_store.get_latest().describe()
    
    @staticmethod
    def get_columns(plot_space_engine : PlotSpaceEngine) -> dict:
        """
        Get column names and their data types.
        args:
            plot_space_engine : PlotSpaceEngine
        Returns:
            dict: {column_name: dtype}
        """
        df = plot_space_engine._data_store.get_latest()
        return {col: str(df[col].dtype) for col in df.columns}
    
    @staticmethod
    def get_head(plot_space_engine: PlotSpaceEngine) -> str:
        df = plot_space_engine._data_store.get_latest()
        head_df = df.head(5)
        return head_df.to_string()