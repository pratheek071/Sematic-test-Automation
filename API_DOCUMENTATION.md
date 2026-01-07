# AI Test Automation API Documentation

## Version Information

**API Version:** 1.0.0  
**Last Updated:** January 2024  
**Base URL:** `http://localhost:8000`  
**Content-Type:** `application/json`

---

## Table of Contents

1. [Overview](#overview)
2. [Base Information](#base-information)
3. [Authentication](#authentication)
4. [Endpoints](#endpoints)
5. [Request and Response Formats](#request-and-response-formats)
6. [Status Codes](#status-codes)
7. [Error Handling](#error-handling)
8. [Integration Flow](#integration-flow)
9. [Important Notes](#important-notes)

---

## Overview

The AI Test Automation API is a RESTful service that enables automated browser testing through natural language descriptions. The API converts test descriptions into executable test automation code, executes tests in specified browsers, and provides detailed results including reports and screenshots.

**Key Features:**
- Natural language test description input
- Multiple browser support (Chrome, Firefox, Edge)
- Asynchronous test execution
- Real-time progress tracking
- HTML report generation
- Screenshot capture
- Test history management

---

## Base Information

**Development Base URL:** `http://localhost:8000`  
**Production Base URL:** *(To be configured)*

**API Documentation:**
- Interactive Swagger UI: `http://localhost:8000/docs`
- ReDoc Documentation: `http://localhost:8000/redoc`

**CORS Configuration:** Enabled for all origins (configure for production)

---

## Authentication

No authentication is required for API access. The API is open for frontend integration.

**Note:** For production deployments, authentication mechanisms should be implemented as per security requirements.

---

## Endpoints

### 1. Health Check

**API Endpoint:** `GET /health`

**Purpose:** The Health Check endpoint serves as a diagnostic tool to verify that the API server is operational and accessible. This endpoint performs a basic connectivity test and returns server status information. It is commonly used during application initialization to ensure the API is available before making other requests. The endpoint performs minimal processing and returns quickly, making it ideal for monitoring and health checks.

**Request Payload:** No request body required. This is a simple GET request with no parameters.

**Response Payload:**

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2024-01-15T10:30:00.123456"
}
```

**Additional Notes:**
- This endpoint should be called during application startup to verify API connectivity
- The `status` field will always return `"healthy"` when the server is running
- The `version` field indicates the current API version for compatibility checking
- The `timestamp` field provides the server's current time in ISO 8601 format
- This endpoint does not require authentication and can be called frequently without performance impact
- Use this endpoint to implement health monitoring and alerting systems

---

### 2. Run Test

**API Endpoint:** `POST /api/tests/run`

**Purpose:** The Run Test endpoint is the primary entry point for initiating automated test execution. This endpoint supports both single and multiple test scenarios using a single `test_description` field, making it flexible and easy to use. The endpoint automatically detects whether the description contains a single scenario or multiple scenarios based on formatting patterns. For single test execution, provide a simple `test_description`. For multiple test scenarios, separate them using semicolons (`;`) or use named test case format (`Test Name: description; Another Test: description`). The endpoint accepts natural language test descriptions and converts them into executable test automation code using AI-powered generation. The endpoint implements an asynchronous execution model, meaning it returns immediately after accepting the test request while the actual test execution occurs in the background. This design prevents frontend applications from blocking while waiting for potentially long-running test operations. The endpoint validates input parameters, creates a unique task identifier, and queues the test for execution. The task identifier returned in the response is essential for tracking test progress and retrieving results through other endpoints.

**Request Payload - Single Scenario:**

```json
{
  "test_description": "navigate to w3schools page click on learn html",
  "website_url": "https://www.w3schools.com/",
  "browser": "chrome",
  "headless": false,
  "feature_name": "w3schools_navigation"
}
```

**Request Payload - Multiple Scenarios (Semicolon Format):**

```json
{
  "test_description": "Navigate to W3Schools and click Learn HTML; Navigate to W3Schools and click Learn CSS",
  "website_url": "https://www.w3schools.com/",
  "browser": "chrome",
  "headless": false,
  "feature_name": "w3schools_multiple_tests"
}
```

**Request Payload - Multiple Scenarios (Named Test Cases Format):**

```json
{
  "test_description": "Login Test: Navigate to login page, enter username and password, click login button; Search Test: Search for 'Python', click first result, verify page loads; Navigation Test: Navigate to homepage, click on products menu, verify products page",
  "website_url": "https://www.example.com",
  "browser": "chrome",
  "headless": false,
  "feature_name": "batch_execution_test"
}
```

**Request Payload - Multiple Scenarios (Numbered Format):**

```json
{
  "test_description": "Scenario 1: Navigate to homepage and verify title; Scenario 2: Search for product and add to cart",
  "website_url": "https://www.example.com",
  "browser": "chrome",
  "headless": false,
  "feature_name": "numbered_scenarios"
}
```

**Request Payload Field Descriptions:**

- `test_description` (String, Required): Natural language description of the test scenario(s) to execute. This field supports both single and multiple scenarios:
  - **Single Scenario:** Provide a simple description like `"navigate to w3schools page click on learn html"`
  - **Multiple Scenarios - Semicolon Format:** Separate scenarios with semicolons: `"scenario 1; scenario 2; scenario 3"`
  - **Multiple Scenarios - Named Format:** Use named test cases: `"Test Name: description; Another Test: description"`
  - **Multiple Scenarios - Numbered Format:** Use numbered scenarios: `"Scenario 1: description; Scenario 2: description"`
  - The AI automatically detects the format and creates appropriate scenarios. Each scenario executes independently with its own browser session.
- `website_url` (String, Required): Target website URL to test. Must be a valid, accessible URL.
- `browser` (String, Optional, Default: `"chrome"`): Browser to use for test execution. Valid values: `"chrome"`, `"firefox"`, `"edge"`.
- `headless` (Boolean, Optional, Default: `true`): When `true`, browser runs in headless mode without visible window. When `false`, browser window is visible during execution, useful for debugging.
- `feature_name` (String, Optional, Default: `null`): Optional custom name for the generated feature file. If not provided, automatically generated from test description by converting to lowercase, replacing special characters with underscores, and limiting to 50 characters.

**Response Payload:**

```json
{
  "task_id": "97bec0e7-32f5-4afe-af2d-1565f2fc9768",
  "status": "pending",
  "message": "Test execution started",
  "created_at": "2024-01-15T10:30:00.123456"
}
```

**Response Payload Field Descriptions:**
- `task_id` (String, UUID): Unique identifier for the test task. **Critical:** Save this value for subsequent API calls to check status and retrieve results.
- `status` (String): Current test status (always `"pending"` initially, indicating the test is queued for execution).
- `message` (String): Human-readable status message providing context about the current state.
- `created_at` (DateTime): Timestamp when the test task was created, useful for tracking and logging.

**Error Response Payloads:**

**HTTP 500 Internal Server Error:**
```json
{
  "detail": "AWS credentials not configured. Please set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY in .env file"
}
```

**HTTP 422 Unprocessable Entity - Missing Required Field:**
```json
{
  "detail": [
    {
      "loc": ["body", "test_description"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

**HTTP 422 Unprocessable Entity - Invalid Input:**
```json
{
  "detail": "test_description field is required"
}
```

**Additional Notes:**
- The endpoint returns HTTP 202 Accepted status code, indicating the request was accepted but processing is not yet complete
- Test execution is asynchronous and non-blocking - the API returns immediately while test runs in background
- The `task_id` returned in the response must be saved and used for all subsequent status checks and result retrieval
- **Single vs Multiple Scenarios:** The endpoint automatically detects whether you're running a single scenario or multiple scenarios based on the `test_description` format:
  - **Single Scenario:** Simple description without semicolons or named test cases (e.g., `"navigate to page and click button"`)
  - **Multiple Scenarios:** Description contains semicolons (`;`) or named test case format (`"Test Name: description; Another Test: description"`)
  - The AI-powered feature generator intelligently parses the description and creates appropriate scenarios
- **Scenario Detection:** The system recognizes these patterns for multiple scenarios:
  - Semicolon-separated: `"scenario 1; scenario 2; scenario 3"`
  - Named test cases: `"Login Test: description; Search Test: description"`
  - Numbered scenarios: `"Scenario 1: description; Scenario 2: description"`
- If `feature_name` is not provided, it is automatically generated from `test_description` by converting to lowercase, replacing special characters with underscores, and limiting to 50 characters
- Test execution typically takes 30 seconds to 5 minutes per scenario depending on complexity
- Multiple tests can be initiated simultaneously - each receives a unique `task_id`
- For multiple scenarios, each scenario executes independently with its own browser session
- The endpoint validates AWS credentials before accepting requests - ensure credentials are properly configured
- All scenarios are created in a single feature file, making it easy to review and manage related tests together

---

### 3. Get Test Status

**API Endpoint:** `GET /api/tests/status/{task_id}`

**Purpose:** The Get Test Status endpoint provides real-time information about the progress and current state of a running test execution. This endpoint is designed to be polled periodically by frontend applications to track test progress and update user interfaces accordingly. The endpoint returns detailed status information including progress percentage, current execution step, and status messages. This enables frontend applications to provide users with real-time feedback about test execution progress. The endpoint supports the asynchronous test execution model by allowing clients to check status without blocking operations. Status values progress through various stages from initial queuing through feature generation, step definition creation, test execution, and finally report generation.

**Request Payload:** No request body required. The `task_id` is provided as a path parameter.

**Path Parameter:**
- `task_id` (String, UUID): Task identifier returned from the Run Test endpoint

**Example Request:** `GET /api/tests/status/97bec0e7-32f5-4afe-af2d-1565f2fc9768`

**Response Payload:**

```json
{
  "task_id": "97bec0e7-32f5-4afe-af2d-1565f2fc9768",
  "status": "executing",
  "progress_percent": 60,
  "current_step": "Test Execution",
  "message": "Executing tests in browser",
  "elapsed_time": null
}
```

**Response Payload Field Descriptions:**
- `task_id` (String): Task identifier matching the requested task
- `status` (String): Current test status indicating the execution phase (see Status Values below)
- `progress_percent` (Integer): Progress percentage from 0 to 100, providing a quantitative measure of completion
- `current_step` (String): Name of the current execution step, providing context about what is happening
- `message` (String): Human-readable status message with additional details about the current state
- `elapsed_time` (Float or Null): Elapsed time in seconds since test start (may be null if not yet calculated)

**Status Values:**

| Status | Description |
|--------|-------------|
| `pending` | Test is queued and waiting to start |
| `generating_feature` | Creating Gherkin feature file from test description using AI |
| `generating_steps` | Generating step definition code using AI |
| `executing` | Running tests in the browser |
| `generating_report` | Creating HTML test report |
| `completed` | Test finished successfully |
| `failed` | Test failed or encountered an error |

**Error Response Payload:**

**HTTP 404 Not Found:**
```json
{
  "detail": "Task not found"
}
```

**Additional Notes:**
- This endpoint should be polled periodically (every 2-3 seconds) during test execution to provide real-time updates
- Continue polling until `status` is `completed` or `failed` (terminal states)
- Update user interface with `progress_percent` for progress bars, `current_step` for step indicators, and `message` for status text
- Stop polling once a terminal state is reached to avoid unnecessary API calls
- The endpoint is lightweight and designed for frequent polling without performance impact
- Status values progress sequentially through the execution phases
- When status reaches `completed` or `failed`, call the Get Test Result endpoint to retrieve final results

---

### 4. Get Test Result

**API Endpoint:** `GET /api/tests/{task_id}/result`

**Purpose:** The Get Test Result endpoint retrieves the comprehensive final results of a completed test execution. This endpoint should only be called after the test status indicates `completed` or `failed` through the Get Test Status endpoint. The endpoint returns detailed information about the test execution including generated files, execution output, screenshots, and error messages if applicable. This endpoint provides all the data necessary for displaying test results to users, including paths to reports and screenshots that can be accessed through other endpoints. The result data persists after test completion, allowing results to be retrieved multiple times or after application restarts.

**Request Payload:** No request body required. The `task_id` is provided as a path parameter.

**Path Parameter:**
- `task_id` (String, UUID): Task identifier returned from the Run Test endpoint

**Example Request:** `GET /api/tests/97bec0e7-32f5-4afe-af2d-1565f2fc9768/result`

**Response Payload:**

```json
{
  "task_id": "97bec0e7-32f5-4afe-af2d-1565f2fc9768",
  "status": "passed",
  "feature_file": "features/w3schools_navigation.feature",
  "steps_generated": 4,
  "execution_result": {
    "status": "completed",
    "return_code": 0,
    "stdout": "Feature: W3Schools Navigation...",
    "stderr": ""
  },
  "report_path": "test_results/report_20240115_103000.html",
  "json_output_path": "test_results/behave_output_20240115_103000.json",
  "screenshots": [
    "test_results/screenshots/scenario_step_20240115_103000.png"
  ],
  "error_message": null,
  "completed_at": "2024-01-15T10:35:00.123456"
}
```

**Response Payload Field Descriptions:**
- `task_id` (String): Task identifier matching the requested task
- `status` (String): Final test status: `"passed"` indicates successful execution, `"failed"` indicates test failure, `"error"` indicates system error
- `feature_file` (String or Null): Path to the generated Gherkin feature file
- `steps_generated` (Integer or Null): Number of step definitions generated by AI
- `execution_result` (Object or Null): Test execution details including return code and output (see Execution Result Object below)
- `report_path` (String or Null): Path to the HTML report file that can be accessed via Download Test Report endpoint
- `json_output_path` (String or Null): Path to the JSON output file with detailed test execution data
- `screenshots` (Array or Null): Array of screenshot file paths (relative paths) captured during test execution
- `error_message` (String or Null): Error message if test failed, providing details about what went wrong
- `completed_at` (DateTime): Timestamp when test execution completed

**Execution Result Object:**

```json
{
  "status": "completed",
  "return_code": 0,
  "stdout": "Feature: W3Schools Navigation...",
  "stderr": ""
}
```

**Execution Result Field Descriptions:**
- `status` (String): Execution status: `"completed"` indicates normal completion, `"error"` indicates execution error
- `return_code` (Integer): Process return code: `0` indicates success, non-zero indicates failure
- `stdout` (String): Standard output from test execution, containing test logs and results
- `stderr` (String): Standard error output from test execution, containing error messages if any

**Error Response Payloads:**

**HTTP 404 Not Found:**
```json
{
  "detail": "Task not found"
}
```

**HTTP 202 Accepted (Test Still Running):**
```json
{
  "detail": "Test still running. Status: executing"
}
```

**Additional Notes:**
- Only call this endpoint after status polling indicates completion (`completed` or `failed` status)
- If called while test is still running, the endpoint returns HTTP 202 with a message indicating the test is still in progress
- Screenshot paths are relative to the API base URL - prepend base URL to display: `http://localhost:8000/{screenshot_path}`
- Results persist after test completion and can be retrieved multiple times
- Use `report_path` with the Download Test Report endpoint to access HTML reports
- The `execution_result` object provides detailed information about test execution for debugging purposes
- `error_message` field contains user-friendly error descriptions when tests fail

---

### 5. Download Test Report

**API Endpoint:** `GET /api/tests/{task_id}/report`

**Purpose:** The Download Test Report endpoint provides access to the comprehensive HTML test report generated after test execution. The report contains detailed information about test execution including test scenarios, step-by-step execution details, pass/fail status, execution times, and visual representations of test results. The report is formatted as a standalone HTML file that can be opened in any web browser, making it easy to share and review test results. The endpoint serves the HTML file with appropriate headers to enable both inline viewing and file download functionality. Reports are generated automatically after test completion and remain available for retrieval.

**Request Payload:** No request body required. The `task_id` is provided as a path parameter.

**Path Parameter:**
- `task_id` (String, UUID): Task identifier returned from the Run Test endpoint

**Example Request:** `GET /api/tests/97bec0e7-32f5-4afe-af2d-1565f2fc9768/report`

**Response Payload:** Returns HTTP 200 OK with HTML file content.

**Response Headers:**
- **Content-Type:** `text/html`
- **Content-Disposition:** `attachment; filename="report_20240115_103000.html"`

**Response Body:** Complete HTML report file containing formatted test execution results

**Error Response Payload:**

**HTTP 404 Not Found:**
```json
{
  "detail": "Report not found"
}
```

**Additional Notes:**
- The report is a standalone HTML file that can be opened directly in any web browser
- Reports include formatted test results, execution details, and visual indicators for pass/fail status
- Use this endpoint to open reports in a new browser tab/window for user viewing
- Reports can also be downloaded as files for archiving or sharing purposes
- Some frontend frameworks support displaying HTML content inline - check framework capabilities
- Reports are generated automatically after test completion - ensure test has finished before requesting report
- Report filenames include timestamps for easy identification and organization
- Reports remain available until explicitly deleted or server data is cleared

---

### 6. Get Screenshots List

**API Endpoint:** `GET /api/tests/{task_id}/screenshots`

**Purpose:** The Get Screenshots List endpoint retrieves a comprehensive list of all screenshot files captured during test execution. Screenshots are automatically captured at various stages of test execution, typically after each test step, to provide visual evidence of test execution and aid in debugging failed tests. This endpoint returns the list of screenshot file paths along with a count, enabling frontend applications to display screenshots in galleries, carousels, or other visual formats. Screenshots are valuable for understanding what happened during test execution, especially when tests fail, as they provide visual context about the browser state at different points in the test.

**Request Payload:** No request body required. The `task_id` is provided as a path parameter.

**Path Parameter:**
- `task_id` (String, UUID): Task identifier returned from the Run Test endpoint

**Example Request:** `GET /api/tests/97bec0e7-32f5-4afe-af2d-1565f2fc9768/screenshots`

**Response Payload:**

```json
{
  "task_id": "97bec0e7-32f5-4afe-af2d-1565f2fc9768",
  "screenshots": [
    "test_results/screenshots/scenario_step_20240115_103000.png",
    "test_results/screenshots/scenario_step_20240115_103001.png"
  ],
  "count": 2
}
```

**Response Payload Field Descriptions:**
- `task_id` (String): Task identifier matching the requested task
- `screenshots` (Array): Array of screenshot file paths (relative paths) captured during test execution
- `count` (Integer): Total number of screenshots available for this test

**Error Response Payload:**

**HTTP 404 Not Found:**
```json
{
  "detail": "Task not found"
}
```

**Additional Notes:**
- Screenshots are automatically captured during test execution at key points (typically after each step)
- Screenshot paths are relative to the API base URL - prepend base URL to display: `http://localhost:8000/{screenshot_path}`
- Screenshots are PNG image files that can be displayed directly in HTML img tags or image components
- Use the `count` field to determine if screenshots are available before attempting to display them
- Screenshots are particularly useful for debugging failed tests as they show the browser state at the time of failure
- Screenshot filenames include timestamps and step information for easy identification
- Screenshots remain available until explicitly deleted or server data is cleared
- Consider implementing lazy loading for screenshot galleries if many screenshots are captured

---

### 7. List All Tests

**API Endpoint:** `GET /api/tests`

**Purpose:** The List All Tests endpoint retrieves a comprehensive list of all test tasks that have been created, regardless of their current status. This endpoint is designed for displaying test history, managing multiple test executions, and providing users with an overview of all their test activities. The endpoint returns summary information for each test including task identifiers, current status, creation timestamps, and progress percentages. This enables frontend applications to build test history views, dashboards, and management interfaces where users can see all their tests at a glance and navigate to specific test details. The endpoint supports use cases such as test history tracking, test management, and providing users with a centralized view of their testing activities.

**Request Payload:** No request body or parameters required.

**Response Payload:**

```json
{
  "total": 5,
  "tasks": [
    {
      "task_id": "97bec0e7-32f5-4afe-af2d-1565f2fc9768",
      "status": "completed",
      "created_at": "2024-01-15T10:30:00.123456",
      "progress": 100
    },
    {
      "task_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "status": "executing",
      "created_at": "2024-01-15T11:00:00.123456",
      "progress": 60
    }
  ]
}
```

**Response Payload Field Descriptions:**
- `total` (Integer): Total number of test tasks in the system
- `tasks` (Array): Array of task summary objects containing basic information about each test

**Task Summary Object:**

```json
{
  "task_id": "97bec0e7-32f5-4afe-af2d-1565f2fc9768",
  "status": "completed",
  "created_at": "2024-01-15T10:30:00.123456",
  "progress": 100
}
```

**Task Summary Field Descriptions:**
- `task_id` (String): Task identifier that can be used with other endpoints to retrieve detailed information
- `status` (String): Current test status indicating execution phase (pending, executing, completed, failed, etc.)
- `created_at` (DateTime): Timestamp when the test task was created, useful for sorting and filtering
- `progress` (Integer): Current progress percentage from 0 to 100, indicating how far the test has progressed

**Additional Notes:**
- This endpoint returns all test tasks regardless of status - use the `status` field to filter or group tests
- Use the `total` field to display the count of tests and implement pagination if needed
- Task summaries provide enough information for list views while detailed information requires calling Get Test Result endpoint
- Use `created_at` timestamps to sort tests chronologically (newest first or oldest first)
- The `progress` field is useful for displaying progress indicators in list views for running tests
- Consider implementing filtering and sorting capabilities in the frontend based on status and creation date
- For detailed test information, use the `task_id` with Get Test Result endpoint
- This endpoint is useful for building test history pages, dashboards, and test management interfaces

---

## Request and Response Formats

### Request Format

All POST requests must include:
- **Content-Type Header:** `application/json`
- **Request Body:** Valid JSON object matching the endpoint specification

### Response Format

All successful responses return JSON objects with the structure defined for each endpoint.

### Date and Time Format

All datetime fields use ISO 8601 format: `YYYY-MM-DDTHH:MM:SS.ffffff`

Example: `2024-01-15T10:30:00.123456`

---

## Status Codes

| HTTP Status Code | Meaning | When It Occurs |
|-----------------|---------|----------------|
| 200 | OK | Successful request with data returned |
| 202 | Accepted | Test execution started successfully |
| 404 | Not Found | Requested resource (task, result, report) does not exist |
| 422 | Unprocessable Entity | Request validation failed (invalid data, missing required fields) |
| 500 | Internal Server Error | Server-side error occurred (configuration issues, system errors) |

---

## Error Handling

### Error Response Format

All error responses follow a consistent JSON structure:

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Common Error Scenarios

**Validation Errors (422):**
- Missing required `test_description` field in request body
- Empty `test_description` field
- Invalid data types
- Invalid URL format
- Invalid browser selection

**Not Found Errors (404):**
- Task identifier does not exist
- Test result not yet available
- Report file not found

**Server Errors (500):**
- AWS credentials not configured
- Internal system failures
- Service unavailability

### Error Handling Best Practices

- Always check HTTP status codes before processing response data
- Display user-friendly error messages based on error details
- Implement retry logic for transient failures
- Log errors for debugging purposes
- Provide fallback behavior when API is unavailable

---

## Integration Flow

### Complete Test Execution Flow

**Step 1: User Input Collection**
- Collect test description from user (supports both single and multiple scenarios)
  - **Single Scenario:** Simple description (e.g., `"navigate to page and click button"`)
  - **Multiple Scenarios:** Use semicolon-separated format (e.g., `"scenario 1; scenario 2"`) or named format (e.g., `"Test Name: description; Another Test: description"`)
- Collect target website URL
- Collect optional configuration (browser, headless mode, feature name)
- Validate input data before submission
- Ensure `test_description` field is provided

**Step 2: Initiate Test Execution**
- Send POST request to `/api/tests/run` with collected data
  - Use `test_description` field for both single and multiple scenarios
  - The system automatically detects the number of scenarios from the description format
- Receive task identifier (`task_id`) in response
- Store task identifier for subsequent requests
- Display "Test started" confirmation to user

**Step 3: Monitor Test Progress**
- Poll `/api/tests/status/{task_id}` endpoint every 2-3 seconds
- Update user interface with:
  - Progress percentage (progress bar)
  - Current step name
  - Status message
- Continue polling until status is `completed` or `failed`

**Step 4: Retrieve Final Results**
- When status indicates completion, call `/api/tests/{task_id}/result`
- Display test results including:
  - Final status (passed/failed)
  - Number of scenarios executed (automatically detected from description)
  - Number of steps generated
  - Error messages (if any)
  - Screenshot thumbnails (captured for each scenario step)
- Provide option to view full report (report shows all scenarios separately)

**Step 5: Report Access**
- Allow user to download or view HTML report via `/api/tests/{task_id}/report`
- Display screenshots using paths from result response
- Enable navigation to detailed test information

### Status Polling Strategy

- **Initial Delay:** Wait 1-2 seconds after test start before first status check
- **Polling Interval:** 2-3 seconds between status checks
- **Maximum Duration:** Tests typically complete within 30 seconds to 5 minutes depending on complexity and number of scenarios (batch tests may take longer)
- **Termination:** Stop polling when status is `completed` or `failed`
- **Error Handling:** If polling fails, retry with exponential backoff

---

## Important Notes

### CORS Configuration

Cross-Origin Resource Sharing (CORS) is enabled for all origins in the current configuration. For production deployments, restrict allowed origins to specific frontend domains.

### Asynchronous Execution

Test execution is asynchronous and non-blocking. The API returns immediately after accepting a test request. Frontend applications must implement polling mechanisms to track progress.

### Task Identifier Management

The `task_id` returned from the Run Test endpoint is critical for all subsequent operations. Implement proper storage and retrieval mechanisms to maintain task identifiers throughout the user session.

### Feature Name Auto-Generation

When `feature_name` is not provided in the request, the system automatically generates a name from `test_description`:
- The generation process includes:
  - Converting to lowercase
  - Replacing spaces and special characters with underscores
  - Limiting to 50 characters
- For multiple scenarios, the name is generated from the first part of the description or uses a generic name based on the content

### Screenshot Path Resolution

Screenshot paths returned in API responses are relative paths. To display screenshots, prepend the API base URL to the path.

### Report File Access

HTML reports are served as downloadable files. Frontend applications can either:
- Open reports in a new browser tab/window
- Download reports as files
- Display report content inline (if framework supports)

### Browser Visibility

When `headless` is set to `false`, browser windows are visible during test execution. This is useful for debugging but may require user attention. Ensure proper window management in the frontend application.

### Production Considerations

Before deploying to production:
- Update CORS configuration to restrict allowed origins
- Implement authentication and authorization mechanisms
- Configure proper error logging and monitoring
- Set up rate limiting to prevent abuse
- Use HTTPS for secure communication
- Configure proper base URL for production environment

### Performance Considerations

- Test execution time varies based on test complexity and number of scenarios (typically 30 seconds to 5 minutes per scenario)
- Single scenario: 30 seconds to 5 minutes
- Multiple scenarios: Each scenario executes independently, total time = sum of individual scenario times
- Multiple tests can run concurrently (different task_ids)
- Status polling should not exceed once per second to avoid unnecessary load
- Implement request timeouts to handle long-running operations
- Tests with many scenarios may take significantly longer - consider breaking into smaller batches if needed

### Data Persistence

Test results and task information persist across server restarts. Task identifiers remain valid until explicitly cleared or expired.

---

## Support and Additional Resources

**Interactive API Documentation:**
- Swagger UI: Available at `/docs` endpoint
- ReDoc: Available at `/redoc` endpoint

**Testing:**
- Use Swagger UI for interactive endpoint testing
- Import provided Postman collection for API testing
- Test all endpoints before production deployment

**Contact:**
For API-related questions or issues, refer to the development team or project documentation.

---

## Document Revision History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | January 2024 | Initial API documentation release |

---

**End of Documentation**

