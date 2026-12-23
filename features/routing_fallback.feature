Feature: Road routing with honest fallback
  OSRM is optional. When it is down the API says so instead of
  inventing road geometry or travel times.

  Scenario: Route request with OSRM reachable
    Given the OSRM service is up with the driving profile
    When the dispatcher requests a route through two waypoints
    Then the response contains road geometry, distance and duration

  Scenario: Route request with OSRM unreachable
    Given the OSRM service is down or routing is disabled
    When the dispatcher requests a route through two waypoints
    Then the API answers 503
    And the fleet map falls back to straight lines and labels them as such

  Scenario: Optimization without OSRM uses straight-line matrix
    Given the OSRM service is down
    When the dispatcher optimizes the current pending orders
    Then the result reports the straight-line matrix as its source
