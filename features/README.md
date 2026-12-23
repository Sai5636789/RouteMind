# Cucumber feature files

Behaviour specifications for the dispatch, tracking, routing-fallback and
auth flows, in Gherkin. These are specifications, not a wired test suite:
step definitions are not yet implemented, so nothing here runs in CI today.
To wire them up, add `cucumber-java` + `cucumber-junit-platform-engine` test
dependencies to `backend/pom.xml`, implement steps against MockMvc (the
existing controller tests show the pattern), and point the runner at this
directory. Scenarios describe behaviour the backend already implements
(consent-free dispatch approval flow, OSRM 503 fallback, JWT login,
Kalman outlier rejection) so they double as acceptance documentation.
