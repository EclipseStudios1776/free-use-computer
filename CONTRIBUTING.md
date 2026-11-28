# Contributing

I welcome noncommercial forks, bug fixes, clearer documentation and reproducible tests. The aim is a small, understandable local development bridge, not a collection of duplicated tools or unsafe shortcuts.

1. Fork the repository and create a focused branch.
2. Work in `source/`. Keep changes small and explain which behavior they improve.
3. Run the existing test suite and add regression tests for new behavior. For Windows GUI changes, provide manual evidence from a harmless test application.
4. Keep the workspace and consent checks intact. Do not introduce credential collection, quota bypasses, unapproved background capture or broad disk access.
5. Open a pull request describing the problem, solution, test results, remaining limitations and any new dependencies with their licenses.

Contributions to this project must be compatible with the repository's noncommercial license. By submitting a contribution intended for inclusion, you confirm that you have the right to provide it under that license. Third-party code must retain its applicable notices.

The downloadable ZIP is a release artifact. Do not manually edit it instead of the source. For a new build, remove generated caches, update the manifests and tests as needed, package one plugin root and regenerate the checksum. Keep archive naming and internal version differences documented.
