"""Private object-storage adapter for material files.

The bucket must be configured as private. This module never creates public
URLs or grants public ACLs. Credentials are read only from server environment.
"""
import os
from typing import Protocol


class StorageConfigurationError(RuntimeError):
    """Raised when private object storage is not configured."""


class StorageOperationError(RuntimeError):
    """Raised when an object-storage operation fails."""


class ObjectStorage(Protocol):
    def put_object(self, key: str, body: bytes, content_type: str) -> None: ...

    def delete_object(self, key: str) -> None: ...


class S3CompatibleStorage:
    def __init__(self, *, client, bucket: str) -> None:
        self._client = client
        self._bucket = bucket

    @classmethod
    def from_environment(cls) -> "S3CompatibleStorage":
        bucket = os.getenv("S3_BUCKET", "").strip()
        access_key = os.getenv("S3_ACCESS_KEY_ID", "").strip()
        secret_key = os.getenv("S3_SECRET_ACCESS_KEY", "").strip()
        if not bucket or not access_key or not secret_key:
            raise StorageConfigurationError(
                "私有对象存储尚未配置，请联系管理员"
            )

        try:
            import boto3
        except ImportError as exc:
            raise StorageConfigurationError(
                "对象存储 SDK 未安装"
            ) from exc

        endpoint_url = os.getenv("S3_ENDPOINT_URL", "").strip() or None
        region_name = os.getenv("S3_REGION", "auto").strip() or "auto"
        try:
            client = boto3.client(
                "s3",
                endpoint_url=endpoint_url,
                region_name=region_name,
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
            )
        except Exception as exc:
            raise StorageConfigurationError(
                "私有对象存储配置无效"
            ) from exc
        return cls(client=client, bucket=bucket)

    def put_object(self, key: str, body: bytes, content_type: str) -> None:
        try:
            self._client.put_object(
                Bucket=self._bucket,
                Key=key,
                Body=body,
                ContentType=content_type,
            )
        except Exception as exc:
            raise StorageOperationError("私有文件存储写入失败") from exc

    def delete_object(self, key: str) -> None:
        try:
            self._client.delete_object(Bucket=self._bucket, Key=key)
        except Exception as exc:
            raise StorageOperationError("私有文件存储清理失败") from exc


def get_object_storage() -> ObjectStorage:
    """FastAPI dependency; fail closed when private storage is unavailable."""
    return S3CompatibleStorage.from_environment()
