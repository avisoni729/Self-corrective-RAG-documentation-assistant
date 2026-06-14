# FastAPI First Steps

Source: https://fastapi.tiangolo.com/tutorial/first-steps/

## Create a First FastAPI App

FastAPI is a modern Python web framework for building APIs. A minimal application looks like this:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def read_root():
    return {"Hello": "World"}
```

Save the code in a file named `main.py` and run it with Uvicorn:

```bash
uvicorn main:app --reload
```

## Path Operations

FastAPI uses Python decorators to declare path operations. Common HTTP methods include:

- `@app.get()` for reading data
- `@app.post()` for creating data
- `@app.put()` for updating data
- `@app.delete()` for deleting data

Each path operation function receives request data and returns a response. FastAPI automatically validates request bodies and query parameters when you use Pydantic models or type hints.

## Interactive Docs

FastAPI automatically generates interactive API documentation:

- Swagger UI at `/docs`
- ReDoc at `/redoc`

These pages are created from your type hints, route definitions, and response models.

## Request Body Validation

Use Pydantic models to define request and response schemas:

```python
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    price: float
    is_offer: bool | None = None

@app.post("/items/")
async def create_item(item: Item):
    return item
```

FastAPI validates incoming JSON against the model and returns helpful validation errors when the payload is invalid.

## Dependency Injection

FastAPI supports dependency injection through the `Depends()` function. Dependencies can provide database sessions, authentication, settings, or shared business logic to route handlers.

```python
from fastapi import Depends

def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: dict = Depends(common_parameters)):
    return commons
```

Dependencies make route handlers smaller and easier to test because shared logic lives in reusable functions.
