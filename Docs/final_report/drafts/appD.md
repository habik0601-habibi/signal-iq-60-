# Appendix D

## General Coding Standards & Guidelines

The coding standards listed in the template were applied to the Python back end, the edge controller, the training code and the TypeScript dashboard. @tbl:standards states how each group of rules is applied and where the code falls short; the gaps are mostly in the first-generation scripts written before the final structure was settled.

Table [id=standards]: Application of the general coding standards in Signal-IQ
| Standard | How it is applied | Known gaps |
|---|---|---|
| Consistent, descriptive naming | snake_case functions, PascalCase classes (PhaseExecutor), UPPER_CASE constants in config.py; verbs such as request, preempt and release. | Lane identifiers appear as lane_0 strings and as integer indices at the server boundary. |
| Comments and layout | Each module has a purpose docstring, comments give reasons, and indentation is four spaces (two in TypeScript). | Some newer modules have fewer docstrings than the earlier ones. |
| Files, folders and classes | Lower-case files grouped by concern (detection, rl, edge, outputs, api), with the safety layer, environment, policies and outputs in their own modules. | Legacy scripts sit at the package root, and perception.py holds several related classes. |
| Scope and access | Helpers are module-private and abstract classes (Perception, SignalOutput) expose only what callers need. | Legacy scripts edit sys.path to import the package. |
| Cohesion, coupling and extension | Strategy interfaces keep the edge controller independent of policy, perception source and output; a new policy needs only a select method. | The server module also holds the first-generation analysis endpoint. |
| DRY | One function builds the observation for training and deployment, and the safety layer is shared by environment and edge. | analyze_road is duplicated in two legacy scripts, and some config constants are unused. |
| Short methods, single responsibility | The safety layer, observation builder and policies are short and tested individually. | api/main.py (about 530 lines) and the edge runner's main function combine several concerns. |
| Exception handling | Network and serial failures are caught where they occur and become states such as server offline; API input is validated by schema. | A few broad exception handlers remain in clean-up code. |
| Consistent logging | The logging module is used with one format in config.py for overrides, connection changes and model loading. | Training scripts print progress to the console instead. |

The 50 automated tests of Chapter 5 and the dashboard type check (`tsc --noEmit`) keep these standards honest. The dashboard still contains four empty placeholder component files and an unchanged starter test, which are listed as maintenance items.
