import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from typing import Optional, BinaryIO
from dotenv import load_dotenv
import os
from log import configure_logger

logger = configure_logger(__file__)

load_dotenv(".env")


class FileServiceClient:
    def __init__(self, timeout: float = 5.0):
        try:
            self.base_url = f"http://{os.environ['MEDIA_SERVER_ADDR']}:{os.environ['MEDIA_SERVER_PORT']}"
        except KeyError as e:
            logger.error(f"Missing environment variable: {e}")
            raise

        self.timeout = timeout
        logger.debug(f"Initializing FileServiceClient → base_url={self.base_url}, timeout={self.timeout}")

        # Create session
        self.session = requests.Session()

        # Retry Strategy
        retries = Retry(
            total=5,
            backoff_factor=0.4,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
            raise_on_status=False
        )

        adapter = HTTPAdapter(max_retries=retries)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        logger.debug("HTTP session initialized with retry strategy.")

    def get_csv_text(self, file_id: str) -> str:
        url = f"{self.base_url}/csv/{file_id}"
        logger.info(f"Requesting CSV file → {url}")

        try:
            response = self.session.get(url, timeout=self.timeout)
            logger.debug(f"Response status code → {response.status_code}")
        except requests.exceptions.Timeout:
            logger.error(f"Timeout while requesting file: {file_id}")
            raise TimeoutError("Request timed out while retrieving file.")
        except requests.exceptions.ConnectionError:
            logger.error("Connection error while reaching media server.")
            raise ConnectionError("Failed to connect to file server.")

        if response.status_code != 200:
            logger.error(f"Server returned {response.status_code}: {response.text}")
            raise Exception(f"Failed: {response.status_code} → {response.text}")

        try:
            data = response.json()
        except ValueError:
            logger.error("Response could not be decoded as JSON.")
            raise ValueError("Invalid JSON received from server.")

        if "content" not in data:
            logger.error("Response JSON missing `content` field.")
            raise ValueError("Server returned invalid response format.")

        logger.info(f"Successfully retrieved file content for: {file_id}")
        return data["content"]

    def upload_image(self, image_buffer: BinaryIO, filename: str = "plot.png") -> dict:
        """Upload an image to the media server"""
        url = f"{self.base_url}/image"
        logger.info(f"Uploading image → {url} (filename: {filename})")

        try:
            # Seek to beginning of buffer
            image_buffer.seek(0)
            
            files = {
                'file': (filename, image_buffer, 'image/png')
            }
            
            response = self.session.post(url, files=files, timeout=self.timeout)
            logger.debug(f"Upload response status code → {response.status_code}")
            
        except requests.exceptions.Timeout:
            logger.error(f"Timeout while uploading image: {filename}")
            raise TimeoutError("Request timed out while uploading image.")
        except requests.exceptions.ConnectionError:
            logger.error("Connection error while reaching media server.")
            raise ConnectionError("Failed to connect to file server.")

        if response.status_code != 201:
            logger.error(f"Server returned {response.status_code}: {response.text}")
            raise Exception(f"Failed to upload image: {response.status_code} → {response.text}")

        try:
            data = response.json()
        except ValueError:
            logger.error("Response could not be decoded as JSON.")
            raise ValueError("Invalid JSON received from server.")

        logger.info(f"Successfully uploaded image: {data.get('file_id', 'unknown')}")
        return data

    def get_image_uri(self, file_id: str) -> str:
        """Generate the URI for retrieving an image"""
        uri = f"{self.base_url}/image/{file_id}"
        logger.debug(f"Generated image URI: {uri}")
        return uri

    def get_image(self, file_id: str) -> bytes:
        """Retrieve image bytes from the media server"""
        url = f"{self.base_url}/image/{file_id}"
        logger.info(f"Requesting image → {url}")

        try:
            response = self.session.get(url, timeout=self.timeout)
            logger.debug(f"Response status code → {response.status_code}")
        except requests.exceptions.Timeout:
            logger.error(f"Timeout while requesting image: {file_id}")
            raise TimeoutError("Request timed out while retrieving image.")
        except requests.exceptions.ConnectionError:
            logger.error("Connection error while reaching media server.")
            raise ConnectionError("Failed to connect to file server.")

        if response.status_code != 200:
            logger.error(f"Server returned {response.status_code}: {response.text}")
            raise Exception(f"Failed to retrieve image: {response.status_code}")

        logger.info(f"Successfully retrieved image: {file_id}")
        return response.content

    def close(self):
        logger.debug("Closing FileServiceClient session.")
        self.session.close()