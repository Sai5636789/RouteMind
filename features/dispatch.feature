Feature: Dispatch plan lifecycle
  A dispatcher builds a plan from pending orders, assigns a driver,
  and approves it before stops are worked.

  Background:
    Given the dispatcher is authenticated
    And there are pending orders and an available driver

  Scenario: Approve a plan and work its stops
    When the dispatcher creates a dispatch plan
    And assigns the driver to the plan
    And approves the plan
    Then the plan status is "APPROVED"
    And the driver route lists the plan stops in order
    When the driver records a stop delivery outcome of "DELIVERED"
    Then that stop is marked delivered

  Scenario: Rejecting a plan leaves orders pending
    When the dispatcher creates a dispatch plan
    And rejects the plan
    Then the plan status is "REJECTED"
    And its orders remain pending for a future plan
