<style>
     .tblheader { 
        background-color: #163880;text-align: left;color:#fff; white-space: nowrap;
     }
    .blackbg {
        background-color:#000;font-weight:bold;
    }
    .whitebg {
        background-color:#fff;font-weight:bold;
    }
</style>

<table style="width: 100%;">
    <tr>
        <td style="" class="whitebg">
            <img src="bluecarbon.png" alt="" style="border:1px solid transparent;">
        </td> 
    </tr>
</table>

# BlueCarbon Cloud Functions CLI
#### Create, test manage and deploy cloud functions in multiple environments. 
#### Features:

<ul>
    <li>Multiple development stages supported (prod, dev etc).</li>
    <li>Cloud Functions run isolated locally.</li>
    <li>Cloud Function dependencies (requirements.txt) installed at runtime and in isolation from project main.</li>
    <li>Common functions imports per stage and injected as dependency at runtime (when run locally)</li>
    <li>Deployment package zipped and shipped to target environment</li>
</ul>



## Setup

```bash
uv sync
```

## Usage

```bash
# Scaffold a new function in a target environment. 
# ie bluecarbon create hello_world dev
bluecarbon create <func_name> <env>

# List functions
# ie bluecarbon list dev
bluecarbon list [--env ENV]

# Validate a function
bluecarbon validate <func_name> <env>

# Show diff between environments of the same function 
# i.e. bluecarbon diff hello_world dev prod
bluecarbon diff <func_name> <env_a> <env_b>

# Promote a function between environments like dev to prod
# i.e. bluecarbon promote hello_world dev prod
# if not already, a dst_env directory and source code will be setup automatically
# and any common libraries used by this function will be prompted to update and overwrite existing (can be ignored)
bluecarbon promote <func_name> <src_env> <dst_env>

# Export a function as a zip
# not really used as deploy does this function also.
bluecarbon export <func_name> <env>
bluecarbon export-all <env>

# Deploy to GCS
# sends a function live to its environment on GCP. Currently with the config detailed below. 
bluecarbon deploy <func_name> <env>

# Deploy All functions in an environment to GCS
# TODO: this isn't yet implemented
bluecarbon deploy-all <env>

# Run locally
bluecarbon run <func_name> <env> [--port 8080]

# Manage dependencies
bluecarbon deps add <package> <func_name> <env>
bluecarbon deps install <func_name> <env>

# Delete a function
bluecarbon delete <func_name> <env>
```


### →  Common Modules
Common modules exist in 'common' folder of the project root, however can be imported as modules as if the folder 
is relative to each cloud function source code.

For example, the following can be added to any function, regardless of the environment (stage) also.

```python
  from common import file_utilities
  from common.path_utilities import some_function
```

When running locally, the python path is modified as required such that the correct modules (specific to an
environment also) and injected at runtime and allowing these module imports to be resolved gracefully.  

For example,  running a function in "dev" environment, the "<root>/common/dev/" common libraries will be injected into 
the invocation as if they resided in <function>/common/ such that the above example imports would resolve.

When the package is deployed to cloud, the files for the target environment are bundled accordingly also such that 
a commons folder is shipped with the distribution and the above imports resolve gracefully as well.

The deps are also built at runtime when locally testing and are installed into a temp dir so they don't dirty this 
projects venv. Temp files get cleaned up when OS clears temp file.

### →  Running locally

Functions can be tested locally by invoking the run command for the function and environment you want to test 
on a specific port. There will be no output until the location:port is hit with a specific request. 

A curl request can be generated which mirrors the cloud invocation payload, for example:

```bash
$ bluecarbon run find_new_files dev --port 8008
$ curl -X POST http://localhost:8008 \
  -H "Content-Type: application/json" \
  -d '{"area": "south-australia", "limit": 2, "skip_already_acquired_files": false, "from_last_file_only": false}'
```

### → GCP Deployment Config
```terminal
$ ... --runtime=python313 --entry-point=run_job --trigger-http --no-allow-unauthenticated --region={region} --project={project_id} 
```
TODO: these configurations (and more nuance/operations) should be put in a config file per function.

### →  Testing the CLI tool itself
```bash
uv run pytest
```

