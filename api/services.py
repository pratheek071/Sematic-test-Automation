"""
Service layer - wraps existing tools for API use
"""
import os
import sys
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.feature_writer import FeatureWriterTool
from tools.step_generator import StepDefinitionGenerator
from tools.test_executor import TestExecutor
from tools.report_generator import ReportGenerator
from api.models import TestRequest, TestResult, TestStatus
from api.background_tasks import task_manager


class TestService:
    """Service for test execution"""
    
    def __init__(self):
        self.feature_writer = FeatureWriterTool()
        self.step_generator = StepDefinitionGenerator()
        self.test_executor = TestExecutor()
        self.report_generator = ReportGenerator()
    
    async def execute_test_async(self, task_id: str, request: TestRequest) -> TestResult:
        """Execute test asynchronously"""
        try:
            test_description = request.test_description
            
            # Step 1: Generate Feature File
            task_manager.update_task(
                task_id, 
                TestStatus.generating_feature,
                progress=20,
                message="Generating feature file from description",
                current_step="Feature Generation"
            )
            
            feature_name = request.feature_name or re.sub(
                r'[^a-zA-Z0-9_]', '_', test_description.lower()[:50]
            )
            
            feature_result = self.feature_writer._run(
                test_description=test_description,
                website_url=request.website_url,
                feature_name=feature_name
            )
            
            # Parse feature result
            feature_result = eval(feature_result) if isinstance(feature_result, str) else feature_result
            
            if feature_result['status'] != 'success':
                return TestResult(
                    task_id=task_id,
                    status="error",
                    error_message=f"Feature generation failed: {feature_result.get('message')}"
                )
            
            feature_file = feature_result['feature_file']
            
            # Step 2: Generate Step Definitions
            task_manager.update_task(
                task_id,
                TestStatus.generating_steps,
                progress=40,
                message="Generating step definitions",
                current_step="Step Generation"
            )
            
            step_result = self.step_generator.generate_steps(feature_file, request.website_url)
            
            if step_result['status'] != 'success':
                return TestResult(
                    task_id=task_id,
                    status="error",
                    feature_file=feature_file,
                    error_message=f"Step generation failed: {step_result.get('message')}"
                )
            
            steps_generated = step_result.get('steps_generated', 0)
            
            # Step 3: Execute Tests
            task_manager.update_task(
                task_id,
                TestStatus.executing,
                progress=60,
                message="Executing test scenario",
                current_step="Test Execution"
            )
            
            # CRITICAL: Log headless value before execution
            print(f"\n{'='*60}")
            print(f"EXECUTING TESTS:")
            print(f"  Browser: {request.browser.value}")
            print(f"  Headless: {request.headless} (type: {type(request.headless)})")
            print(f"  Website: {request.website_url}")
            print(f"{'='*60}\n")
            
            exec_result = self.test_executor.execute_tests(
                feature_file_path=feature_file,
                browser=request.browser.value,
                headless=request.headless
            )
            
            # Step 4: Generate Report
            task_manager.update_task(
                task_id,
                TestStatus.generating_report,
                progress=80,
                message="Generating report",
                current_step="Report Generation"
            )
            
            # Find latest JSON output
            results_dir = Path("test_results")
            json_files = list(results_dir.glob("behave_output_*.json"))
            json_output_path = None
            report_path = None
            
            if json_files:
                json_output_path = str(max(json_files, key=os.path.getmtime))
                try:
                    report_path = self.report_generator.generate_report(json_output_path)
                except Exception as e:
                    print(f"Report generation error: {e}")
            
            # Collect screenshots
            screenshots_dir = results_dir / "screenshots"
            screenshots = []
            if screenshots_dir.exists():
                screenshots = [str(f) for f in screenshots_dir.glob("*.png")]
            
            # Determine final status
            if exec_result['return_code'] == 0:
                final_status = "passed"
            elif exec_result['status'] == 'error':
                final_status = "error"
            else:
                final_status = "failed"
            
            task_manager.update_task(
                task_id,
                TestStatus.completed,
                progress=100,
                message="Test execution completed",
                current_step="Completed"
            )
            
            # Limit screenshots
            screenshot_limit = 10
            
            return TestResult(
                task_id=task_id,
                status=final_status,
                feature_file=feature_file,
                steps_generated=steps_generated,
                execution_result=exec_result,
                report_path=str(report_path) if report_path else None,
                json_output_path=str(json_output_path) if json_output_path else None,
                screenshots=screenshots[:screenshot_limit]
            )
            
        except Exception as e:
            task_manager.update_task(
                task_id,
                TestStatus.failed,
                progress=0,
                message=f"Error: {str(e)}",
                current_step="Error"
            )
            return TestResult(
                task_id=task_id,
                status="error",
                error_message=str(e)
            )


# Global service instance
test_service = TestService()




