from fastapi import FastAPI, UploadFile, HTTPException, status
from fastapi.responses import StreamingResponse
import uvicorn
from contextlib import asynccontextmanager
import tempfile
import os
import io
from log import configure_logger
from session import get_client, store_csv_file, list_csv_files, read_csv_file, store_image_file, read_image_file
from dotenv import load_dotenv

load_dotenv(".env")

logger = configure_logger(__file__)

# Allowed image MIME types
ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/jpg", 
    "image/png",
    "image/gif",
    "image/webp",
    "image/bmp",
    "image/tiff"
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = get_client()
    logger.info("✅ MongoDB Connected")
    yield
    logger.info("🛑 Closing MongoDB Connection")
    client.close()


app = FastAPI(lifespan=lifespan)


# -------------------- CSV ROUTES -------------------- #

@app.post("/csv", status_code=status.HTTP_201_CREATED)
async def upload_csv_file(file: UploadFile):
    """Upload CSV file to GridFS (CSV only)"""
    if file.content_type != "text/csv":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="❌ Only CSV files are allowed."
        )

    try:
        # Create temp file that is NOT locked on Windows
        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
            temp_path = tmp.name
            tmp.write(await file.read())

        # Now close the temp file → allows re-opening on Windows
        file_id = store_csv_file(temp_path)

        logger.info(f"📦 CSV Upload successful: {file.filename} (id={file_id})")
        return {"message": "CSV file uploaded.", "file_id": file_id}

    except Exception as e:
        logger.error(f"CSV Upload Error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="CSV upload failed."
        )
    finally:
        # Always remove temp file safely
        try:
            os.remove(temp_path)
        except Exception:
            pass


@app.get("/csv")
def list_csv():
    """List all uploaded CSV files"""
    return list_csv_files()


@app.get("/csv/{file_id}")
def read_csv(file_id: str):
    """Read CSV file content"""
    try:
        data = read_csv_file(file_id)
        return {"file_id": file_id, "content": data}
    except Exception as e:
        logger.error(f"CSV Read Error: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


# -------------------- IMAGE ROUTES -------------------- #

@app.post("/image", status_code=status.HTTP_201_CREATED)
async def upload_image_file(file: UploadFile):
    """Upload image file to GridFS (Images only)"""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"❌ Only image files are allowed. Supported types: {', '.join(ALLOWED_IMAGE_TYPES)}"
        )

    try:
        # Create temp file for image
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            temp_path = tmp.name
            tmp.write(await file.read())

        # Store image in GridFS
        file_id = store_image_file(temp_path, file.filename, file.content_type)

        logger.info(f"🖼️ Image Upload successful: {file.filename} (id={file_id})")
        return {
            "message": "Image uploaded.", 
            "file_id": file_id,
            "filename": file.filename,
            "content_type": file.content_type
        }

    except Exception as e:
        logger.error(f"Image Upload Error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image upload failed."
        )
    finally:
        # Always remove temp file safely
        try:
            os.remove(temp_path)
        except Exception:
            pass


@app.get("/image/{file_id}")
def get_image(file_id: str):
    """Retrieve image file from GridFS"""
    try:
        image_data, content_type, filename = read_image_file(file_id)
        
        # Return image as streaming response
        return StreamingResponse(
            io.BytesIO(image_data),
            media_type=content_type,
            headers={
                "Content-Disposition": f'inline; filename="{filename}"'
            }
        )
    except Exception as e:
        logger.error(f"Image Read Error: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


# -------------------- RUN SERVER -------------------- #

if __name__ == "__main__":
    uvicorn.run(
        app, 
        host=os.environ["MEDIA_SERVER_ADDR"], 
        port=int(os.environ["MEDIA_SERVER_PORT"])
    )