"""Standard mapper interface.

Pydantic already covers dict <-> model in both directions, so mappers exist
only for genuine transformations (domain objects -> response DTOs).  All
mappers expose the same ``map`` method so they are interchangeable and a
subclass needing extra work can override ``map`` and delegate to
``super().map(...)``.
"""

import abc


class Mapper(abc.ABC):

    @abc.abstractmethod
    def map(self, source):
        """Transform ``source`` into the mapper's target type."""
