For local dev with root directory as working directory, this import works:

```
from common.path_utilities import ...
```

The build script copies this folder into each function before deploy. This means the same import statement works in production as well

However, if a function .py file wants to import from a local file then use relative import paths:

```
from .local_utilities import ...
```


Note that if importing common utilities, all packages that utilities file depends on must be imported too.