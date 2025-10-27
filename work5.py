from typing import List, Optional
from pydantic import BaseModel, Field

class Book(BaseModel):
    
    title: str
    