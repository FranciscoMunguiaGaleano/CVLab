# System architecture

The React UI sends HTTP requests to the Flask backend. Its device manager creates CVLabCore clients for individual instruments. The interactive workflow runner also creates its own clients, so set the simulation environment variable separately when launching it manually.

```mermaid
flowchart LR
  UI[React] --> API[Flask]
  API --> Core[CVLabCore]
  API --> Runner[Workflow runner]
  Runner --> Core
  Core --> Sim[Dummy HTTP and TCP services]
  Core --> Pi[Raspberry Pi services]
  Core --> Board[Arduino and Opta controllers]
  Runner --> Reports[Measurements and reports]
  API --> Reports
```

The physical stack uses Raspberry Pi services for serial machines and instruments, and TCP controllers for accessories. The Pi repository also includes scripts/phmetterToledo_server.py for Toledo readings. The simulators model protocol responses and approximate state.

## Updating a component

Commit and push changes in the component repository first. From the parent, review `git diff --submodule=log`, stage the component path, and commit the new pointer. Push the parent after the referenced commit is available. Use `git submodule status` to check revisions. The frontend checkout is nested at CVLabUIFrontend/frontend.
