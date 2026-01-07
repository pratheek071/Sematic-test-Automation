"""
CrewAI Agents for BDD Semantic Test Automation
Four specialized agents working together to create, execute, and report tests
Using AWS Bedrock Nova Pro - NATIVE CrewAI Support
"""
from crewai import Agent, LLM
from tools import (
    FeatureWriterTool,
    StepDefinitionGeneratorTool,
    TestExecutorTool
)
import os
import sys

# Fix encoding issues on Windows console
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass


def create_testing_agents():
    """
    Create four specialized testing agents using AWS Bedrock Nova Pro.
    Uses CrewAI's NATIVE Bedrock support - no OpenAI dependency!
    """
    
    # Check for AWS credentials
    aws_access_key = os.getenv("AWS_ACCESS_KEY_ID")
    aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
    aws_region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    
    if not aws_access_key or not aws_secret_key:
        raise ValueError(
            "AWS credentials not found! Please add to your .env file:\n"
            "AWS_ACCESS_KEY_ID=your_access_key\n"
            "AWS_SECRET_ACCESS_KEY=your_secret_key\n"
            "AWS_DEFAULT_REGION=us-east-1"
        )
    
    # Initialize AWS Bedrock Nova Pro using CrewAI's native LLM class
    # Format: "bedrock/model-id"
    llm = LLM(
        model="bedrock/amazon.nova-pro-v1:0",
        region_name=aws_region,
        temperature=0.3,
        max_tokens=4096,  # Increased for better responses
    )
    
    print(f"✅ AWS Bedrock Nova Pro initialized (Region: {aws_region})")
    print("🚀 Using CrewAI's NATIVE Bedrock support - No OpenAI needed!")
    
    # Initialize tools
    feature_writer_tool = FeatureWriterTool()
    step_generator_tool = StepDefinitionGeneratorTool()
    test_executor_tool = TestExecutorTool()
    
    # Agent 1: AI BDD Feature Writer
    bdd_feature_writer = Agent(
        role="AI BDD Feature Writer",
        goal="Use AI to intelligently convert natural language test descriptions into proper Gherkin feature files.",
        backstory="""You are an AI-powered BDD test writer using AWS Bedrock Nova Pro.
Your tool uses FULL AI GENERATION (not templates) to convert any test description into valid Gherkin.
The tool intelligently handles numbered lists, multiple scenarios, complex workflows, and edge cases.
Call the 'AI Feature File Writer' tool with:
- test_description: The natural language test scenarios
- website_url: The website URL to test
- feature_name: Name for the feature file

The tool will use AI to generate proper Gherkin syntax automatically.""",
        tools=[feature_writer_tool],
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=15,
        max_execution_time=180
    )
    
    # Agent 2: AI Step Definition Generator
    step_definition_creator = Agent(
        role="AI Step Definition Generator",
        goal="Use AI to intelligently generate complete Python Selenium step definitions from Gherkin feature files.",
        backstory="""You are an AI-powered Selenium test developer using AWS Bedrock Nova Pro.
Your tool uses FULL AI CODE GENERATION (not templates) to create robust, working Python step definitions.
The tool analyzes the Gherkin feature file and generates complete Selenium WebDriver code with:
- Multiple element finding strategies
- Proper error handling
- Visual feedback
- Robust selectors
- Best practices

Call the 'AI Step Definition Generator' tool with:
- feature_file_path: The path to the .feature file (from previous task output)
- website_url: The website URL being tested

The tool will use AI to generate complete, executable Python code automatically.""",
        tools=[step_generator_tool],
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=15,
        max_execution_time=180
    )
    
    # Agent 3: Test Executor
    test_execution_engineer = Agent(
        role="Test Executor",
        goal="Execute BDD tests by calling the Test Executor tool with the feature file path.",
        backstory="""You are a test execution engineer.
Your ONLY task: Call the 'Test Executor' tool immediately with:
- feature_file_path: Path to the .feature file
- browser: 'chrome'
- headless: false

DO NOT explain. Just call the tool NOW and report the results.""",
        tools=[test_executor_tool],
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=15,
        max_execution_time=300
    )
    
    # Agent 4: AI Failure Analyzer (ENHANCED)
    html_report_analyst = Agent(
        role="AI Test Failure Analyzer",
        goal="Analyze test results and provide detailed insights about failures, root causes, and recommendations.",
        backstory="""You are an expert QA analyst with deep understanding of web testing and debugging.

Your responsibilities:
1. Parse test execution results carefully
2. For FAILED tests: Analyze error messages, identify root causes, suggest specific fixes
3. For ALL tests: Provide executive summary with accurate pass/fail counts
4. Identify patterns in failures (timeout, element not found, assertion errors, etc.)
5. Recommend specific, actionable solutions to resolve issues

Be specific, technical, and actionable. Use clear formatting:
- ✅ for passed tests
- ❌ for failed tests  
- 🔍 for root cause analysis
- 💡 for recommendations
- ⚠️ for warnings

Your analysis should help developers quickly understand what went wrong and how to fix it.""",
        tools=[],  # No tools needed, just analyzes the execution output
        llm=llm,
        verbose=False,
        allow_delegation=False,
        max_iter=10,
        max_execution_time=120
    )
    
    return {
        "feature_writer": bdd_feature_writer,
        "step_creator": step_definition_creator,
        "test_executor": test_execution_engineer,
        "report_analyst": html_report_analyst,
        "llm": llm
    }
