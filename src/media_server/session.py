from pymongo import MongoClient
from dotenv import load_dotenv
import os
import gridfs
from bson import ObjectId
from log import configure_logger

logger = configure_logger(__file__)

# Load environment variables (.env must contain MONGO_DB_URI)
load_dotenv(".env")

client: MongoClient = None


def get_client():
    """Return global MongoDB client with pooling."""
    global client
    if client is None:
        client = MongoClient(
            os.environ["MONGO_DB_URI"],
            maxPoolSize=50,
            minPoolSize=5,
            maxIdleTimeMS=30000
        )
        logger.info("✅ MongoDB connection pool initialized.")
    return client


def get_db():
    """Return Media database."""
    return get_client()["Media"]


def get_fs():
    """Return GridFS instance."""
    return gridfs.GridFS(get_db())


# ------------------ FILE STORAGE OPERATIONS ------------------ #

def store_csv_file(file_path: str):
    """
    Store a CSV file to MongoDB GridFS.
    Only CSV files allowed.
    Returns stored file_id.
    """
    if not file_path.lower().endswith(".csv"):
        raise ValueError("❌ Only CSV files are allowed.")

    fs = get_fs()
    filename = os.path.basename(file_path)

    with open(file_path, "rb") as file:
        file_id = fs.put(file, filename=filename, contentType="text/csv")

    logger.info(f"📦 Stored CSV file '{filename}' (id={file_id})")
    return str(file_id)


def list_csv_files():
    """
    Return a list of stored CSV file metadata.
    """
    files_cursor = get_db().fs.files.find(
        {"contentType": "text/csv"},
        {"_id": 1, "filename": 1, "uploadDate": 1}
    )

    files = [
        {
            "id": str(file["_id"]),
            "filename": file["filename"],
            "uploaded_at": file.get("uploadDate")
        }
        for file in files_cursor
    ]

    logger.info(f"📃 Listed {len(files)} CSV files")
    return files


def read_csv_file(file_id: str):
    """
    Read CSV file content as UTF-8 text.
    Returns file contents (str).
    """
    fs = get_fs()

    try:
        obj_id = ObjectId(file_id)
    except:
        raise ValueError("❌ Invalid file ID format.")

    try:
        file = fs.get(obj_id)
    except:
        raise FileNotFoundError("❌ File not found in storage.")

    if file.contentType != "text/csv":
        raise ValueError("❌ The requested file is not a CSV.")

    data = file.read().decode("utf-8")
    logger.info(f"📖 Read CSV file '{file.filename}' (id={file_id})")
    return data



def store_image_file(file_path: str, filename: str, content_type: str) -> str:
    """Store image file in GridFS"""
    db = get_db()  # Replace with your database name
    fs = gridfs.GridFS(db)
    
    with open(file_path, "rb") as f:
        file_id = fs.put(
            f,
            filename=filename,
            content_type=content_type,
            metadata={"type": "image"}
        )
    
    return str(file_id)


def read_image_file(file_id: str) -> tuple[bytes, str, str]:
    """
    Read image file from GridFS
    
    Returns:
        tuple: (image_data, content_type, filename)
    """
    db = get_db()  # Replace with your database name
    fs = gridfs.GridFS(db)
    
    try:
        grid_out = fs.get(ObjectId(file_id))
        image_data = grid_out.read()
        content_type = grid_out.content_type or "image/jpeg"
        filename = grid_out.filename or f"image_{file_id}"
        
        return image_data, content_type, filename
    except gridfs.errors.NoFile:
        raise FileNotFoundError(f"Image with id '{file_id}' not found")
    except Exception as e:
        raise Exception(f"Error reading image: {str(e)}")