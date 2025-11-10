from plot_space.plot_space_engine.plot_space_engine import PlotSpaceEngine
import pandas as pd
import numpy as np


class AlterData:

    @staticmethod
    def change_column_name(plot_space_engine: PlotSpaceEngine, old_name: str, new_name: str):
        df = plot_space_engine._data_store.get_latest()
        df.rename(columns={old_name: new_name}, inplace=True)
        plot_space_engine._data_store.add_new_state(df)
        return f"column renamed from '{old_name}' to '{new_name}'"

    @staticmethod
    def rename_columns(plot_space_engine: PlotSpaceEngine, rename_map: dict):
        df = plot_space_engine._data_store.get_latest()
        df.rename(columns=rename_map, inplace=True)
        plot_space_engine._data_store.add_new_state(df)
        return f"columns renamed: {rename_map}"

    @staticmethod
    def drop_column(plot_space_engine: PlotSpaceEngine, col_name: str):
        df = plot_space_engine._data_store.get_latest()
        df.drop(columns=[col_name], inplace=True)
        plot_space_engine._data_store.add_new_state(df)
        return f"column '{col_name}' has been dropped"

    @staticmethod
    def add_column(plot_space_engine: PlotSpaceEngine, col_name: str, value=None):
        df = plot_space_engine._data_store.get_latest()
        df[col_name] = value
        plot_space_engine._data_store.add_new_state(df)
        return f"column '{col_name}' added with value '{value}'"

    @staticmethod
    def reorder_columns(plot_space_engine: PlotSpaceEngine, new_order: list):
        df = plot_space_engine._data_store.get_latest()
        df = df[new_order]
        plot_space_engine._data_store.add_new_state(df)
        return f"columns reordered to: {new_order}"

    @staticmethod
    def select_columns(plot_space_engine: PlotSpaceEngine, keep_columns: list):
        df = plot_space_engine._data_store.get_latest()
        df = df[keep_columns]
        plot_space_engine._data_store.add_new_state(df)
        return f"kept only these columns: {keep_columns}"

    @staticmethod
    def drop_rows_by_condition(plot_space_engine: PlotSpaceEngine, condition: str):
        df = plot_space_engine._data_store.get_latest()
        df = df.query(f"not ({condition})")
        plot_space_engine._data_store.add_new_state(df)
        return f"rows where ({condition}) were removed"

    # -----------------------------------------------------------
    # TRANSFORMATIONS
    # -----------------------------------------------------------

    @staticmethod
    def min_max_scale(plot_space_engine: PlotSpaceEngine, col_name: str):
        df = plot_space_engine._data_store.get_latest()
        col = df[col_name]
        df[col_name] = (col - col.min()) / (col.max() - col.min())
        plot_space_engine._data_store.add_new_state(df)
        return f"column '{col_name}' scaled using Min-Max scaling (0-1 range)"

    @staticmethod
    def standard_scale(plot_space_engine: PlotSpaceEngine, col_name: str):
        df = plot_space_engine._data_store.get_latest()
        col = df[col_name]
        df[col_name] = (col - col.mean()) / col.std()
        plot_space_engine._data_store.add_new_state(df)
        return f"column '{col_name}' standardized (Z-score scaling)"

    @staticmethod
    def log_scale(plot_space_engine: PlotSpaceEngine, col_name: str):
        df = plot_space_engine._data_store.get_latest()
        df[col_name] = np.log1p(df[col_name])
        plot_space_engine._data_store.add_new_state(df)
        return f"column '{col_name}' transformed using log scaling (log1p)"

    @staticmethod
    def normalize_column(plot_space_engine: PlotSpaceEngine, col_name: str):
        df = plot_space_engine._data_store.get_latest()
        col = df[col_name]
        df[col_name] = col / np.sqrt((col ** 2).sum())
        plot_space_engine._data_store.add_new_state(df)
        return f"column '{col_name}' normalized to unit vector length"

    @staticmethod
    def scale_multiple_columns(plot_space_engine: PlotSpaceEngine, cols: list):
        df = plot_space_engine._data_store.get_latest()
        df[cols] = (df[cols] - df[cols].mean()) / df[cols].std()
        plot_space_engine._data_store.add_new_state(df)
        return f"columns {cols} scaled using standard scaling (Z-score)"
    
    
