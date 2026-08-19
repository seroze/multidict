

from abc import ABC, abstractmethod 
from typing import Any, Iterable, Iterator, Mapping


class AbstractReadOnlyMultiDict(ABC):

    @abstractmethod 
    def __getitem__(self, key: str): 
        ... 

    @abstractmethod
    def getall(self, key: str) -> list[Any]:
        ... 

    @abstractmethod 
    def __contains__(self, key: str) -> bool:
        ... 
        
    @abstractmethod 
    def __len__(self) -> int:
        ... 

    @abstractmethod
    def items(self) -> list[tuple[str, Any]]:
        ... 

    @abstractmethod
    def keys(self) -> list[str]:
        ...

    @abstractmethod 
    def values(self) -> list[Any]:
        ...

    @abstractmethod
    def __iter__(self) -> Iterator[str]:
        # Iterate over the keys 
        ...

        