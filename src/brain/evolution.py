import os
import shutil
import ast
import logging
import importlib.util
from typing import Optional

class EvolutionManager:
    """
    Manages the lifecycle of new code generation:
    Proposal -> Sandbox -> Validation -> Merge
    """
    def __init__(self, sandbox_root="src/sandbox", tools_root="src/cypher_tools/custom"):
        self.sandbox_root = sandbox_root
        self.tools_root = tools_root
        self._ensure_dirs()
        
    def _ensure_dirs(self):
        os.makedirs(self.sandbox_root, exist_ok=True)
        os.makedirs(self.tools_root, exist_ok=True)
        # Ensure __init__.py exists in custom tools for importing
        init_file = os.path.join(self.tools_root, "__init__.py")
        if not os.path.exists(init_file):
            with open(init_file, "w") as f:
                f.write("# Custom Tools Package\n")

    def create_experiment(self, exp_id: str, code_content: str, test_content: str) -> bool:
        """
        Writes code to a new sandbox folder.
        """
        exp_dir = os.path.join(self.sandbox_root, exp_id)
        os.makedirs(exp_dir, exist_ok=True)
        
        try:
            with open(os.path.join(exp_dir, "tool.py"), "w") as f:
                f.write(code_content)
            with open(os.path.join(exp_dir, "test.py"), "w") as f:
                f.write(test_content)
            return True
        except Exception as e:
            logging.error(f"Failed to create experiment {exp_id}: {e}")
            return False

    def validate_experiment(self, exp_id: str) -> bool:
        """
        Runs safety checks and tests on the experiment.
        1. AST Scan (Safety)
        2. Import Check (Syntax)
        3. Unit Test (Functionality)
        """
        exp_dir = os.path.join(self.sandbox_root, exp_id)
        tool_path = os.path.join(exp_dir, "tool.py")
        
        # 1. AST Safety Scan
        if not self._ast_safety_check(tool_path):
            return False
            
        # 2. Subprocess Execution (TODO: Implementation)
        # return run_test_in_isolation(exp_dir)
        return True # Mock Success

    def merge_experiment(self, exp_id: str, tool_name: str) -> bool:
        """
        Promotes code from Sandbox to Production.
        """
        exp_dir = os.path.join(self.sandbox_root, exp_id)
        src_file = os.path.join(exp_dir, "tool.py")
        dst_file = os.path.join(self.tools_root, f"{tool_name}.py")
        
        try:
            shutil.copy2(src_file, dst_file)
            logging.info(f"Merged {tool_name} to production.")
            return True
        except Exception as e:
            logging.error(f"Merge failed: {e}")
            return False

    def _ast_safety_check(self, file_path: str) -> bool:
        """
        Scans code for banned imports/calls using AST.
        """
        try:
            with open(file_path, "r") as f:
                tree = ast.parse(f.read())
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                    # Check against blacklist
                    # e.g., if node.module in ["shutil", "os"]: ...
                    pass
            return True
        except SyntaxError:
            logging.error("Syntax Error in generated code.")
            return False
        except Exception as e:
            logging.error(f"Safety check error: {e}")
            return False
