# AppMap

AppMap is a local application capability, execution, and debugging mapper.

It progressively builds a persistent model of an application from whatever evidence it can obtain.

AppMap can work with:

- source code
- source trees
- scripts
- executable files
- libraries
- command-line applications
- desktop applications
- UI information
- runtime execution

It is deliberately purpose-agnostic. AppMap is not designed around one programming language, application type, framework, operating system, or purpose.

When AppMap cannot determine something reliably, it preserves the uncertainty as `UNRESOLVED` or `UNKNOWN` instead of silently inventing an answer or discarding the evidence.

---

## 1. What AppMap Provides

AppMap combines multiple analysis layers into one model.

```text
                 ┌──────────────┐
                 │  Source Code │
                 └──────┬───────┘
                        │
                 ┌──────▼───────┐
┌──────────────┐ │   AppMap     │ ┌──────────────┐
│  Executable │─┤    Model     ├─│      UI      │
└──────────────┘ │              │ └──────────────┘
                 └──────┬───────┘
                        │
                 ┌──────▼───────┐
                 │    Runtime   │
                 │  Observation │
                 └──────┬───────┘
                        │
              ┌─────────▼─────────┐
              │ Evidence + Logs + │
              │ Terminal/HTML Map │
              └───────────────────┘
