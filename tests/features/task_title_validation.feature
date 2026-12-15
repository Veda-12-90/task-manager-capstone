@EPMCDMETST-79314
Feature: Server-side task title validation
  As a user of the Task Manager
  I want the server to validate task titles
  So that tasks always have a meaningful title of at most 100 characters

  Background:
    Given the Task Manager API is running with an empty task list

  # ---------- Positive scenarios ----------

  @positive
  Scenario: Create a task with a valid title
    When I create a task with the title "Learn Python"
    Then the response status is 201
    And the response task title is "Learn Python"

  @positive
  Scenario: Leading and trailing whitespace is trimmed on create
    When I create a task with the title "  Learn Python  "
    Then the response status is 201
    And the response task title is "Learn Python"

  @positive @boundary
  Scenario: A title of exactly 100 characters is accepted
    When I create a task with a title of 100 characters
    Then the response status is 201
    And the response task title has 100 characters

  @positive
  Scenario: Update a task with a valid new title
    Given a task exists with the title "Old title"
    When I update that task with the title "New title"
    Then the response status is 200
    And the response task title is "New title"

  @positive
  Scenario: Updating without a title leaves the title unchanged
    Given a task exists with the title "Keep me"
    When I update that task with only completed set to true
    Then the response status is 200
    And the response task title is "Keep me"

  # ---------- Negative scenarios ----------

  @negative @boundary
  Scenario: A title of 101 characters is rejected on create
    When I create a task with a title of 101 characters
    Then the response status is 400
    And the response body contains an "error" message
    And no task is stored

  @negative
  Scenario: An empty title is rejected on create
    When I create a task with the title ""
    Then the response status is 400
    And the response body contains an "error" message
    And no task is stored

  @negative
  Scenario: A title made only of whitespace is rejected on create
    When I create a task with a title consisting only of spaces and tabs
    Then the response status is 400
    And the response body contains an "error" message

  @negative
  Scenario: A create request without a title field is rejected
    When I create a task with a JSON body that has no "title" field
    Then the response status is 400
    And the response body contains an "error" message

  @negative
  Scenario: A non-string title is rejected on create
    When I create a task with the numeric title 123
    Then the response status is 400
    And the response body contains an "error" message

  @negative
  Scenario: A request body that is not a JSON object is rejected
    When I send a create request whose body is not valid JSON
    Then the response status is 400
    And the response body contains an "error" message

  @negative @boundary
  Scenario: An update with a 101-character title is rejected and the task is unchanged
    Given a task exists with the title "Original Task"
    When I update that task with a title of 101 characters
    Then the response status is 400
    And the response body contains an "error" message
    And the stored task title is still "Original Task"

  @negative
  Scenario: An update with a whitespace-only title is rejected and the task is unchanged
    Given a task exists with the title "Original Task"
    When I update that task with a title consisting only of spaces
    Then the response status is 400
    And the stored task title is still "Original Task"
