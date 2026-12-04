# Agentic Innovation Studio: publication standard

A card is ready to publish when a reader can **understand it, run it, observe it fail safely, and adapt it** without asking the author for missing files.

| Required | Evidence the editor checks |
| --- | --- |
| A real decision boundary | Open with one concrete situation, its consequences, and what the card does not solve. Label fictional or synthetic examples. |
| A complete workflow | Show inputs, outputs, decision authority, stopping conditions, and how to verify the result. Add a filled example and a copyable template. |
| All runnable source | Include every source file, fixtures or example inputs, runtime version, and dependencies. Include one command that reproduces the example without private keys. |
| Failure cases | Include automated tests for the expected path and at least two meaningful refusal or error paths. Never present an untested happy path as production evidence. |
| A real release archive | Link this card’s own ZIP prominently from its article. Do not send the reader to a collection-wide archive. Download it anonymously, extract into a clean folder and run the advertised commands against the extracted files. Ensure the ZIP has a README and licence and contains no credentials, personal records or caches. |
| Repeatable release | Include a version or identifiable artifact name, source location, author credit, reuse terms and known limits. If the repository and article have separate URLs, check that they point to the intended release and make the card-specific source and tests easy to locate. |
| Review | A second reader reproduces the example from the public artifact. The article separates simulation, verified behavior, and requirements for live deployment. |

For a changed publication, retest the download, source and commands together. Do not silently replace an older version with a new one whose results differ. On Wix, retain the text and illustration when adding a download. In the public GitHub repository, link to each card from the collection index.

**Licence split:** Python source and tests use AGPL-3.0-only and include the full GNU licence text. Editorial text, non-code templates and designated original illustrations use CC BY-SA 4.0.
