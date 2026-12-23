Feature: GPS tracking with Kalman smoothing
  Vehicle positions are smoothed so map markers do not jitter and
  multipath jumps do not teleport vehicles.

  Scenario: Noisy fixes are smoothed toward the true track
    Given a vehicle driving north at a steady speed
    When 200 GPS fixes with about 5 m of noise arrive at 1 Hz
    Then the filtered position error is smaller than the raw fix error
    And the estimated speed is within 3 m/s of the true speed

  Scenario: An outlier jump is rejected
    Given a vehicle with an established filtered position
    When a fix arrives about 11 km away one second later
    Then the fix is rejected as an outlier
    And the filtered position stays near the previous position
    And the rejected-outlier count increases by one
