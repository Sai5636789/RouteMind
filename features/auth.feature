Feature: Dispatcher authentication
  One dispatcher account signs in with a JWT; writes require it.

  Scenario: Successful login
    When the dispatcher posts valid credentials to /api/v1/auth/login
    Then the response contains a JWT
    And authenticated requests with that token succeed

  Scenario: Wrong password is rejected
    When the dispatcher posts an invalid password to /api/v1/auth/login
    Then the API answers 401
    And no token is issued

  Scenario: Write without a token is rejected
    When a client creates a vehicle without an Authorization header
    Then the API answers 401
