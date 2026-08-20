"""In-memory stand-in for the boto3 S3 client surface S3DataStore uses."""


class _NoSuchKey(Exception):
    pass


class _ClientError(Exception):
    pass


class _Exceptions:
    NoSuchKey = _NoSuchKey
    ClientError = _ClientError


class _Body:

    def __init__(self, data: bytes, truncate_to: int | None):
        self._data = data if truncate_to is None else data[:truncate_to]

    def read(self) -> bytes:
        return self._data


class FakeS3Client:

    exceptions = _Exceptions()

    def __init__(self):
        self.objects: dict[str, bytes] = {}
        self.get_count = 0
        self.truncate_next_read_to: int | None = None

    def get_object(self, Bucket, Key):
        self.get_count += 1
        if Key not in self.objects:
            raise self.exceptions.NoSuchKey(Key)
        data = self.objects[Key]
        truncate = self.truncate_next_read_to
        self.truncate_next_read_to = None
        return {"Body": _Body(data, truncate), "ContentLength": len(data)}

    def put_object(self, Bucket, Key, Body):
        self.objects[Key] = Body

    def head_object(self, Bucket, Key):
        if Key not in self.objects:
            raise self.exceptions.ClientError(Key)
        return {}

    def get_paginator(self, name):
        objects = self.objects

        class _Paginator:
            def paginate(self, Bucket, Prefix):
                keys = [k for k in sorted(objects) if k.startswith(Prefix)]
                yield {"Contents": [{"Key": k} for k in keys]}

        return _Paginator()
