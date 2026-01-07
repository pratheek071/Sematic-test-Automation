"""
CrewAI Tasks for BDD Semantic Test Automation - DIRECT TOOL USAGE
"""
from crewai import Task


def create_testing_tasks(agents, website_url, test_description, browser="chrome", feature_name="test"):
    """Create tasks that directly invoke tools without overthinking."""
    
    # Task 1: Create Feature File
    feature_writing_task = Task(
        description=f"""Call Feature Writer tool NOW with:
- test_description: {test_description}
- website_url: {website_url}
- feature_name: {feature_name}""",
        agent=agents["feature_writer"],
        expected_output="Feature file path (e.g., features/xxx.feature)"
    )
    
    # Task 2: Generate Step Definitions
    step_generation_task = Task(
        description=f"""Call Step Definition Generator tool NOW with:
- feature_file_path: [get from previous task output]
- website_url: {website_url}""",
        agent=agents["step_creator"],
        expected_output="Step definitions file path",
        context=[feature_writing_task]
    )
    
    # Task 3: Execute Tests - LIVE BROWSER
    test_execution_task = Task(
        description=f"""Call Test Executor tool NOW with:
- feature_file_path: [get from Task 1 output]
- browser: {browser}
- headless: false (browser will be VISIBLE)

Watch the browser window open and run tests LIVE!""",
        agent=agents["test_executor"],
        expected_output="Test results with pass rate",
        context=[feature_writing_task, step_generation_task]
    )
    
    # Task 4: AI Failure Analysis (ENHANCED)
    report_generation_task = Task(
        description=f"""Analyze the test execution results from Task 3 and provide a comprehensive analysis:

**REQUIRED SECTIONS:**

1. **📊 EXECUTIVE SUMMARY**
   - Total scenarios executed
   - Number passed (✅)
   - Number failed (❌)
   - Pass rate percentage
   
2. **❌ FAILURE ANALYSIS** (if any failures exist)
   For EACH failed test, provide:
   - Test/Scenario name
   - Which step failed
   - Root cause analysis (element not found, timeout, assertion failed, etc.)
   - Specific error message
   - Actionable fix recommendation (e.g., "Update locator to use ID instead of text", 
     "Increase wait time to 15 seconds", "Verify element is visible before clicking")

3. **✅ SUCCESS SUMMARY** (if tests passed)
   - List passed test names
   - Congratulate on successful execution
   
4. **💡 RECOMMENDATIONS**
   - Suggest test improvements
   - Flag potential flaky tests (timeouts, intermittent issues)
   - Recommend better locator strategies if needed

**FORMATTING:**
- Use clear section headers with emojis
- Use bullet points for readability
- Be specific and technical
- Make recommendations actionable

Parse the execution output carefully to extract pass/fail counts and error details.""",
        agent=agents["report_analyst"],
        expected_output="Detailed AI analysis with pass/fail counts, failure root causes, and actionable recommendations",
        context=[test_execution_task]
    )
    
    return [
        feature_writing_task,
        step_generation_task,
        test_execution_task,
        report_generation_task
    ]
