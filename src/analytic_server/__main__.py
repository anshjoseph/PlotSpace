from fastapi import FastAPI, HTTPException
import uvicorn
import time
import io
import asyncio

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend for server-side plotting
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

from libs.media import FileServiceClient
from log import configure_logger
from dotenv import load_dotenv
import os

load_dotenv()

logger = configure_logger(__file__)
app = FastAPI()

media = FileServiceClient()
sns.set_style("whitegrid")


# ---------- UTILITIES ---------- #

async def load_csv(file_id: str) -> pd.DataFrame:
    try:
        logger.info(f"Loading CSV file: {file_id}")
        csv_content = await asyncio.to_thread(media.get_csv_text, file_id)
        df = await asyncio.to_thread(pd.read_csv, io.StringIO(csv_content))
        logger.info(f"CSV loaded successfully: {file_id} - Shape: {df.shape}")
        return df
    except Exception as e:
        logger.error(f"CSV Load Error for {file_id}: {str(e)[:100]}")
        raise HTTPException(status_code=404, detail="CSV not found")


async def save_plot_to_service(fig=None, filename: str = "plot.png") -> dict:
    """Save plot to image service and return file info"""
    buf = io.BytesIO()
    if fig:
        fig.tight_layout()
        fig.savefig(buf, format="png", dpi=120)
        plt.close(fig)
    else:
        plt.tight_layout()
        plt.savefig(buf, format="png", dpi=120)
        plt.close()
    buf.seek(0)
    
    
    result = await asyncio.to_thread(media.upload_image, buf, filename)
    logger.info(f"Plot saved: {result['file_id']}")
    return result
    


def get_image_uri(file_id: str) -> str:
    """Generate image URI for a given file_id"""
    return media.get_image_uri(file_id)


def detect_outliers_iqr(series: pd.Series) -> dict:
    """Detect outliers using IQR method"""
    Q1 = series.quantile(0.25)
    Q3 = series.quantile(0.75)
    IQR = Q3 - Q1
    lower_bound = Q1 - 1.5 * IQR
    upper_bound = Q3 + 1.5 * IQR
    outliers = series[(series < lower_bound) | (series > upper_bound)]
    
    return {
        "Q1": float(Q1),
        "Q3": float(Q3),
        "IQR": float(IQR),
        "lower_bound": float(lower_bound),
        "upper_bound": float(upper_bound),
        "outlier_count": len(outliers),
        "outlier_percentage": float(len(outliers) / len(series) * 100),
        "outlier_indices": outliers.index.tolist()[:50]  # Limit to 50 indices
    }


def detect_outliers_zscore(series: pd.Series, threshold=3) -> dict:
    """Detect outliers using Z-score method"""
    z_scores = np.abs(stats.zscore(series.dropna()))
    outliers = series[z_scores > threshold]
    
    return {
        "threshold": threshold,
        "outlier_count": len(outliers),
        "outlier_percentage": float(len(outliers) / len(series) * 100),
        "max_zscore": float(z_scores.max()) if len(z_scores) > 0 else 0
    }


# ---------- ROUTES ---------- #

@app.get("/health")
async def health() -> float:
    logger.debug("Health check endpoint called")
    return time.time()


@app.get("/columns/{file_id}")
async def get_columns(file_id: str):
    """Get column information with data types and basic stats"""
    logger.info(f"Fetching columns for file: {file_id}")
    df = await load_csv(file_id)
    
    columns_info = {}
    for col in df.columns:
        columns_info[col] = {
            "dtype": str(df[col].dtype),
            "null_count": int(df[col].isna().sum()),
            "null_percentage": float(df[col].isna().sum() / len(df) * 100),
            "unique_count": int(df[col].nunique()),
            "sample_values": df[col].dropna().head(5).tolist()
        }
    
    logger.info(f"Columns info retrieved for {file_id}: {len(columns_info)} columns")
    return {
        "file_id": file_id,
        "total_columns": len(df.columns),
        "columns": columns_info
    }


@app.get("/info/{file_id}")
async def file_info(file_id: str):
    logger.info(f"Fetching file info for: {file_id}")
    df = await load_csv(file_id)
    
    info = {
        "file_id": file_id,
        "rows": len(df),
        "columns": list(df.columns),
        "data_types": df.dtypes.astype(str).to_dict(),
        "null_counts": df.isna().sum().to_dict(),
        "unique_counts": df.nunique().to_dict(),
    }
    logger.info(f"File info retrieved: {file_id} - {len(df)} rows, {len(df.columns)} columns")
    return info


@app.get("/stats/{file_id}")
async def full_statistics(file_id: str):
    logger.info(f"Calculating full statistics for: {file_id}")
    df = await load_csv(file_id)
    numeric_df = df.select_dtypes(include=np.number)
    
    if numeric_df.empty:
        logger.warning(f"No numeric columns found in {file_id}")
        return {"file_id": file_id, "error": "No numeric columns found"}
    
    logger.info(f"Computing statistics for {len(numeric_df.columns)} numeric columns")
    stats_dict = await asyncio.to_thread(lambda: {
        "file_id": file_id,
        "mean": numeric_df.mean().to_dict(),
        "median": numeric_df.median().to_dict(),
        "mode": numeric_df.mode().iloc[0].to_dict() if not numeric_df.mode().empty else {},
        "std": numeric_df.std().to_dict(),
        "variance": numeric_df.var().to_dict(),
        "min": numeric_df.min().to_dict(),
        "max": numeric_df.max().to_dict(),
        "range": (numeric_df.max() - numeric_df.min()).to_dict(),
        "covariance": numeric_df.cov().to_dict(),
        "correlation": numeric_df.corr().to_dict(),
        "skewness": numeric_df.skew().to_dict(),
        "kurtosis": numeric_df.kurtosis().to_dict(),
        "iqr": (numeric_df.quantile(0.75) - numeric_df.quantile(0.25)).to_dict(),
        "quartiles": {
            "Q1": numeric_df.quantile(0.25).to_dict(),
            "Q2": numeric_df.quantile(0.50).to_dict(),
            "Q3": numeric_df.quantile(0.75).to_dict()
        }
    })
    
    logger.info(f"Statistics computed successfully for {file_id}")
    return stats_dict


@app.get("/outliers/{file_id}")
async def detect_outliers(file_id: str, column: str, method: str = "iqr"):
    """Detect outliers in a specific column using IQR or Z-score method"""
    logger.info(f"Detecting outliers in {file_id}, column: {column}, method: {method}")
    df = await load_csv(file_id)
    
    if column not in df.columns:
        logger.error(f"Column {column} not found in {file_id}")
        raise HTTPException(status_code=404, detail=f"Column '{column}' not found")
    
    if not pd.api.types.is_numeric_dtype(df[column]):
        logger.error(f"Column {column} is not numeric in {file_id}")
        raise HTTPException(status_code=400, detail=f"Column '{column}' must be numeric")
    
    series = df[column].dropna()
    
    if method.lower() == "iqr":
        result = detect_outliers_iqr(series)
    elif method.lower() == "zscore":
        result = detect_outliers_zscore(series)
    else:
        logger.error(f"Invalid outlier detection method: {method}")
        raise HTTPException(status_code=400, detail="Method must be 'iqr' or 'zscore'")
    
    logger.info(f"Outliers detected: {result['outlier_count']} outliers ({result['outlier_percentage']:.2f}%)")
    return {
        "file_id": file_id,
        "column": column,
        "method": method,
        "total_values": len(series),
        **result
    }


# ---------- PLOTTING ASYNC (HUE SUPPORTED + STATISTICS) ---------- #

async def plot_async(func):
    return await asyncio.to_thread(func)


@app.get("/plot/hist/{file_id}")
async def histogram(file_id: str, column: str, hue: str = None):
    logger.info(f"Generating histogram for {file_id}, column: {column}, hue: {hue}")
    df = await load_csv(file_id)
    
    if column not in df.columns:
        logger.error(f"Column {column} not found")
        raise HTTPException(status_code=404, detail=f"Column '{column}' not found")

    def run():
        plt.figure(figsize=(7, 4))
        sns.histplot(data=df, x=column, hue=hue, kde=True)
        plt.title(f"Distribution of {column}")
    
    await plot_async(run)
    plot_info = await save_plot_to_service(filename=f"hist_{column}.png")
    
    series = df[column].dropna()
    stats_info = {
        "mean": float(series.mean()),
        "median": float(series.median()),
        "std": float(series.std()),
        "skewness": float(series.skew()),
        "kurtosis": float(series.kurtosis())
    }
    
    logger.info(f"Histogram generated for {column}")
    return {
        "file_id": file_id,
        "column": column,
        "plot_file_id": plot_info["file_id"],
        "plot_uri": get_image_uri(plot_info["file_id"]),
        "statistics": stats_info
    }


@app.get("/plot/dist/{file_id}")
async def distplot(file_id: str, column: str, hue: str = None):
    logger.info(f"Generating distribution plot for {file_id}, column: {column}")
    df = await load_csv(file_id)

    def run():
        plt.figure(figsize=(7, 4))
        sns.kdeplot(data=df, x=column, hue=hue, fill=True)
        plt.title(f"KDE Plot of {column}")
    
    await plot_async(run)
    plot_info = await save_plot_to_service(filename=f"dist_{column}.png")
    
    series = df[column].dropna()
    stats_info = {
        "mean": float(series.mean()),
        "median": float(series.median()),
        "std": float(series.std())
    }
    
    logger.info(f"Distribution plot generated for {column}")
    return {
        "file_id": file_id,
        "column": column,
        "plot_file_id": plot_info["file_id"],
        "plot_uri": get_image_uri(plot_info["file_id"]),
        "statistics": stats_info
    }


@app.get("/plot/scatter/{file_id}")
async def scatter(file_id: str, x: str, y: str, hue: str = None):
    logger.info(f"Generating scatter plot for {file_id}, x: {x}, y: {y}")
    df = await load_csv(file_id)

    def run():
        plt.figure(figsize=(7, 4))
        sns.scatterplot(data=df, x=x, y=y, hue=hue)
        plt.title(f"{y} vs {x}")
    
    await plot_async(run)
    plot_info = await save_plot_to_service(filename=f"scatter_{x}_{y}.png")
    
    correlation = df[[x, y]].corr().iloc[0, 1] if len(df[[x, y]].dropna()) > 0 else 0
    stats_info = {
        "correlation": float(correlation),
        "x_mean": float(df[x].mean()),
        "y_mean": float(df[y].mean())
    }
    
    logger.info(f"Scatter plot generated, correlation: {correlation:.3f}")
    return {
        "file_id": file_id,
        "plot_file_id": plot_info["file_id"],
        "plot_uri": get_image_uri(plot_info["file_id"]),
        "statistics": stats_info
    }


@app.get("/plot/line/{file_id}")
async def line(file_id: str, column: str, hue: str = None):
    logger.info(f"Generating line plot for {file_id}, column: {column}")
    df = await load_csv(file_id)

    def run():
        plt.figure(figsize=(7, 4))
        sns.lineplot(data=df, x=df.index, y=column, hue=hue)
        plt.title(f"Time Series: {column}")
    
    await plot_async(run)
    plot_info = await save_plot_to_service(filename=f"line_{column}.png")
    
    series = df[column].dropna()
    stats_info = {
        "mean": float(series.mean()),
        "trend": "increasing" if series.iloc[-1] > series.iloc[0] else "decreasing",
        "volatility": float(series.std())
    }
    
    logger.info(f"Line plot generated for {column}")
    return {
        "file_id": file_id,
        "plot_file_id": plot_info["file_id"],
        "plot_uri": get_image_uri(plot_info["file_id"]),
        "statistics": stats_info
    }


@app.get("/plot/box/{file_id}")
async def box(file_id: str, x: str, y: str, hue: str = None):
    logger.info(f"Generating box plot for {file_id}, x: {x}, y: {y}")
    df = await load_csv(file_id)

    def run():
        plt.figure(figsize=(7, 4))
        sns.boxplot(data=df, x=x, y=y, hue=hue)
        plt.title(f"Box Plot: {y} by {x}")
    
    await plot_async(run)
    plot_info = await save_plot_to_service(filename=f"box_{x}_{y}.png")
    
    outliers = detect_outliers_iqr(df[y].dropna())
    stats_info = {
        "median": float(df[y].median()),
        "iqr": outliers["IQR"],
        "outlier_count": outliers["outlier_count"],
        "outlier_percentage": outliers["outlier_percentage"]
    }
    
    logger.info(f"Box plot generated, outliers: {outliers['outlier_count']}")
    return {
        "file_id": file_id,
        "plot_file_id": plot_info["file_id"],
        "plot_uri": get_image_uri(plot_info["file_id"]),
        "statistics": stats_info
    }


@app.get("/plot/violin/{file_id}")
async def violin(file_id: str, x: str, y: str, hue: str = None):
    logger.info(f"Generating violin plot for {file_id}, x: {x}, y: {y}")
    df = await load_csv(file_id)

    def run():
        plt.figure(figsize=(7, 4))
        sns.violinplot(data=df, x=x, y=y, hue=hue, split=True)
        plt.title(f"Violin Plot: {y} by {x}")
    
    await plot_async(run)
    plot_info = await save_plot_to_service(filename=f"violin_{x}_{y}.png")
    
    stats_info = {
        "median": float(df[y].median()),
        "mean": float(df[y].mean()),
        "std": float(df[y].std())
    }
    
    logger.info(f"Violin plot generated for {y}")
    return {
        "file_id": file_id,
        "plot_file_id": plot_info["file_id"],
        "plot_uri": get_image_uri(plot_info["file_id"]),
        "statistics": stats_info
    }


@app.get("/plot/outliers/{file_id}")
async def plot_outliers(file_id: str, column: str, method: str = "iqr"):
    """Generate a scatter plot highlighting outliers"""
    logger.info(f"Generating outlier plot for {file_id}, column: {column}, method: {method}")
    df = await load_csv(file_id)
    
    if column not in df.columns:
        logger.error(f"Column {column} not found")
        raise HTTPException(status_code=404, detail=f"Column '{column}' not found")
    
    series = df[column].dropna()
    
    if method.lower() == "iqr":
        outlier_info = detect_outliers_iqr(series)
        lower = outlier_info["lower_bound"]
        upper = outlier_info["upper_bound"]
        outliers_mask = (series < lower) | (series > upper)
    else:
        z_scores = np.abs(stats.zscore(series))
        outliers_mask = z_scores > 3
        outlier_info = detect_outliers_zscore(series)
    
    def run():
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
        
        # Scatter plot with outliers highlighted
        ax1.scatter(series.index, series, c=outliers_mask, cmap='coolwarm', alpha=0.6)
        ax1.axhline(series.mean(), color='green', linestyle='--', label='Mean')
        ax1.set_xlabel('Index')
        ax1.set_ylabel(column)
        ax1.set_title(f'Outliers in {column} ({method.upper()})')
        ax1.legend()
        
        # Box plot
        sns.boxplot(y=series, ax=ax2)
        ax2.set_title(f'Box Plot: {column}')
        
        return fig
    
    fig = await plot_async(run)
    plot_info = await save_plot_to_service(fig=fig, filename=f"outliers_{column}_{method}.png")
    
    logger.info(f"Outlier plot generated: {outlier_info['outlier_count']} outliers found")
    return {
        "file_id": file_id,
        "column": column,
        "method": method,
        "plot_file_id": plot_info["file_id"],
        "plot_uri": get_image_uri(plot_info["file_id"]),
        "statistics": outlier_info
    }


@app.get("/plot/pair/{file_id}")
async def pairplot(file_id: str, hue: str = None):
    logger.info(f"Generating pair plot for {file_id}")
    df = await load_csv(file_id)

    def run():
        g = sns.pairplot(df, hue=hue)
        return g.fig
    
    fig = await plot_async(run)
    plot_info = await save_plot_to_service(fig=fig, filename=f"pairplot_{file_id}.png")
    
    numeric_df = df.select_dtypes(include=np.number)
    corr_matrix = numeric_df.corr()
    stats_info = {
        "numeric_columns": len(numeric_df.columns),
        "strongest_correlation": float(corr_matrix.abs().unstack().sort_values(ascending=False).iloc[1])
    }
    
    logger.info(f"Pair plot generated for {len(numeric_df.columns)} columns")
    return {
        "file_id": file_id,
        "plot_file_id": plot_info["file_id"],
        "plot_uri": get_image_uri(plot_info["file_id"]),
        "statistics": stats_info
    }


@app.get("/plot/heatmap/{file_id}")
async def heatmap(file_id: str):
    logger.info(f"Generating correlation heatmap for {file_id}")
    df = await load_csv(file_id)
    
    numeric_df = df.select_dtypes(include=np.number)
    if numeric_df.empty:
        logger.error("No numeric columns for heatmap")
        raise HTTPException(status_code=400, detail="No numeric columns found")

    def run():
        corr = numeric_df.corr()
        plt.figure(figsize=(8, 6))
        sns.heatmap(corr, annot=True, fmt=".2f", cmap="crest", center=0)
        plt.title("Correlation Matrix")
    
    await plot_async(run)
    plot_info = await save_plot_to_service(filename=f"heatmap_{file_id}.png")
    
    corr = numeric_df.corr()
    stats_info = {
        "max_correlation": float(corr.abs().unstack().sort_values(ascending=False).iloc[1]),
        "mean_correlation": float(corr.abs().mean().mean()),
        "highly_correlated_pairs": int((corr.abs() > 0.7).sum().sum() / 2 - len(corr))
    }
    
    logger.info(f"Heatmap generated, max correlation: {stats_info['max_correlation']:.3f}")
    return {
        "file_id": file_id,
        "plot_file_id": plot_info["file_id"],
        "plot_uri": get_image_uri(plot_info["file_id"]),
        "statistics": stats_info
    }


if __name__ == "__main__":
    logger.info(f"Starting analytics server on {os.environ['ANALYTIC_SERVER_ADDR']}:{os.environ['ANALYTIC_SERVER_PORT']}")
    uvicorn.run(app, host=os.environ["ANALYTIC_SERVER_ADDR"], port=int(os.environ["ANALYTIC_SERVER_PORT"]))