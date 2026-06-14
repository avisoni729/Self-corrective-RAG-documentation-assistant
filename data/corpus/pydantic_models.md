# Pydantic Models

Source: https://docs.pydantic.dev/latest/concepts/models/

## Defining Models

Pydantic models define structured data using Python type hints. Validation happens automatically when model instances are created.

```python
from pydantic import BaseModel

class User(BaseModel):
    id: int
    name: str
    email: str
```

If invalid data is passed, Pydantic raises a `ValidationError` with detailed field-level messages.

## Field Validation

Pydantic supports constraints through `Field()` and built-in validators:

```python
from pydantic import BaseModel, Field

class Product(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(gt=0)
    tags: list[str] = Field(default_factory=list)
```

Common validations include minimum/maximum values, regex patterns, and required vs optional fields.

## Model Configuration

Pydantic v2 models use `model_config` to control behavior:

```python
from pydantic import BaseModel, ConfigDict

class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    api_key: str
    debug: bool = False
```

Setting `extra="forbid"` prevents unexpected fields from being accepted silently.

## Nested Models

Models can contain other models, enabling complex request/response schemas:

```python
class Address(BaseModel):
    city: str
    country: str

class Customer(BaseModel):
    name: str
    address: Address
```

Nested validation ensures the full object graph is checked recursively.

## JSON Schema and Serialization

Pydantic models can export JSON Schema and serialize to JSON-compatible dictionaries:

```python
user = User(id=1, name="Ada", email="ada@example.com")
user.model_dump()
user.model_dump_json()
```

This makes Pydantic a strong fit for FastAPI request/response models and configuration loading.

## Settings Management

The `pydantic-settings` package loads configuration from environment variables and `.env` files:

```python
from pydantic_settings import BaseSettings

class AppSettings(BaseSettings):
    database_url: str
    max_retries: int = 3
```

Settings objects are commonly cached and injected into application services.
