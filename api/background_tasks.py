"""
Background task management for async test execution
"""
import uuid
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional
from api.models import TestStatus, TestResult


class TaskManager:
    """Manages background test execution tasks"""
    
    def __init__(self):
        self.tasks: Dict[str, Dict] = {}
        self.results: Dict[str, TestResult] = {}
        self.storage_file = Path("test_results/task_storage.json")
        self.storage_file.parent.mkdir(parents=True, exist_ok=True)
        self._load_from_file()
    
    def _load_from_file(self):
        """Load tasks and results from file if exists"""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Restore tasks (status as string, will be converted when needed)
                    for task_id, task_data in data.get('tasks', {}).items():
                        status_str = task_data.get('status', 'pending')
                        try:
                            status = TestStatus(status_str)
                        except ValueError:
                            status = TestStatus.pending
                        
                        created_at_str = task_data.get('created_at')
                        if isinstance(created_at_str, str):
                            try:
                                created_at = datetime.fromisoformat(created_at_str)
                            except:
                                created_at = datetime.now()
                        else:
                            created_at = datetime.now()
                        
                        self.tasks[task_id] = {
                            'task_id': task_id,
                            'status': status,
                            'created_at': created_at,
                            'progress': task_data.get('progress', 0),
                            'message': task_data.get('message', ''),
                            'current_step': task_data.get('current_step', '')
                        }
                    
                    # Restore results metadata (full objects loaded on demand)
                    # Results are stored separately and loaded when needed
            except Exception as e:
                print(f"Warning: Could not load tasks from file: {e}")
    
    def _save_to_file(self):
        """Save tasks and results to file"""
        try:
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                tasks_data = {}
                for task_id, task_data in self.tasks.items():
                    status = task_data.get('status')
                    if isinstance(status, TestStatus):
                        status = status.value
                    
                    created_at = task_data.get('created_at')
                    if isinstance(created_at, datetime):
                        created_at = created_at.isoformat()
                    
                    tasks_data[task_id] = {
                        'task_id': task_id,
                        'status': status,
                        'created_at': created_at,
                        'progress': task_data.get('progress', 0),
                        'message': task_data.get('message', ''),
                        'current_step': task_data.get('current_step', '')
                    }
                
                # Also save results metadata
                results_data = {}
                for task_id, result in self.results.items():
                    if isinstance(result, TestResult):
                        completed_at = result.completed_at
                        if isinstance(completed_at, datetime):
                            completed_at = completed_at.isoformat()
                        elif isinstance(completed_at, str):
                            pass  # Already a string
                        else:
                            completed_at = datetime.now().isoformat()
                        
                        results_data[task_id] = {
                            'task_id': result.task_id,
                            'status': result.status,
                            'feature_file': result.feature_file,
                            'steps_generated': result.steps_generated,
                            'report_path': result.report_path,
                            'json_output_path': result.json_output_path,
                            'screenshots': result.screenshots,
                            'error_message': result.error_message,
                            'completed_at': completed_at,
                            'execution_result': result.execution_result
                        }
                
                json.dump({
                    'tasks': tasks_data,
                    'results': results_data
                }, f, indent=2, default=str)
        except Exception as e:
            print(f"Warning: Could not save tasks to file: {e}")
    
    def create_task(self, task_id: str = None) -> str:
        """Create a new task"""
        if not task_id:
            task_id = str(uuid.uuid4())
        
        self.tasks[task_id] = {
            'task_id': task_id,
            'status': TestStatus.pending,
            'created_at': datetime.now(),
            'progress': 0,
            'message': '',
            'current_step': ''
        }
        self._save_to_file()
        return task_id
    
    def update_task(self, task_id: str, status: TestStatus, progress: int = None, 
                   message: str = "", current_step: str = ""):
        """Update task status"""
        if task_id in self.tasks:
            self.tasks[task_id]['status'] = status
            self.tasks[task_id]['message'] = message
            self.tasks[task_id]['current_step'] = current_step
            self.tasks[task_id]['updated_at'] = datetime.now()
            if progress is not None:
                self.tasks[task_id]['progress'] = progress
            self._save_to_file()
    
    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """Get current task status"""
        if task_id not in self.tasks:
            return None
        return self.tasks[task_id]
    
    def save_result(self, task_id: str, result: TestResult):
        """Save final test result"""
        self.results[task_id] = result
        if task_id in self.tasks:
            self.tasks[task_id]['status'] = TestStatus.completed
        self._save_to_file()
    
    def get_result(self, task_id: str) -> Optional[TestResult]:
        """Get test result"""
        # First check in-memory
        if task_id in self.results:
            return self.results[task_id]
        
        # If not in memory, try loading from file
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    result_data = data.get('results', {}).get(task_id)
                    if result_data:
                        # Reconstruct TestResult from saved data
                        completed_at_str = result_data.get('completed_at')
                        try:
                            if isinstance(completed_at_str, str):
                                completed_at = datetime.fromisoformat(completed_at_str)
                            else:
                                completed_at = datetime.now()
                        except:
                            completed_at = datetime.now()
                        
                        result = TestResult(
                            task_id=result_data.get('task_id', task_id),
                            status=result_data.get('status', 'unknown'),
                            feature_file=result_data.get('feature_file'),
                            steps_generated=result_data.get('steps_generated'),
                            execution_result=result_data.get('execution_result'),
                            report_path=result_data.get('report_path'),
                            json_output_path=result_data.get('json_output_path'),
                            screenshots=result_data.get('screenshots'),
                            error_message=result_data.get('error_message'),
                            completed_at=completed_at
                        )
                        # Cache it in memory
                        self.results[task_id] = result
                        return result
            except Exception as e:
                print(f"Warning: Could not load result from file: {e}")
        
        return None


# Global task manager instance
task_manager = TaskManager()

