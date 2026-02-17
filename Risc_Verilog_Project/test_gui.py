import unittest
import tkinter as tk
import os
from gui import SimulatorGUI


class TestSimulatorGUI(unittest.TestCase):

    def setUp(self):
        """Runs before every test: Sets up a virtual GUI environment."""
        # Create a hidden Tkinter root window
        self.root = tk.Tk()
        self.root.withdraw()

        # Initialize the application
        self.app = SimulatorGUI(self.root)

        # Temporary Assembly code for testing
        self.test_code = """
        addi R1, R0, 10
        addi R2, R0, 20
        add R3, R1, R2
        sw R3, 10(R0)
        """

    def tearDown(self):
        """Runs after every test: Performs cleanup."""
        self.root.destroy()
        # Remove the temporary file created during tests
        if os.path.exists("program.asm"):
            os.remove("program.asm")

    def test_initial_state(self):
        """Tests the initial state of the simulator."""
        print("\n--- Test 1: Initial State Check ---")
        self.assertFalse(
            self.app.program_loaded, "Program should not be loaded initially."
        )
        self.assertEqual(
            self.app.cpu.clock_cycle, 0, "Cycle count should be 0 initially."
        )
        print("✅ Initial state is correct.")

    def test_compile_and_load(self):
        """Tests the compile and load functionality."""
        print("\n--- Test 2: Compilation and Loading ---")

        # Write test code to the editor
        self.app.txt_editor.delete("1.0", tk.END)
        self.app.txt_editor.insert(tk.END, self.test_code)

        # Trigger the compile function
        self.app.compile_and_load()

        # assertions
        self.assertTrue(
            os.path.exists("program.asm"), "'program.asm' file must be created."
        )
        self.assertTrue(self.app.program_loaded, "'program_loaded' flag must be True.")
        self.assertGreater(
            len(self.app.cpu.instruction_memory),
            0,
            "Instructions must be loaded into CPU memory.",
        )
        print("✅ Code successfully assembled and loaded.")

    def test_step_execution(self):
        """Tests the Step Forward functionality."""
        print("\n--- Test 3: Step Forward Function ---")

        # Load the code first
        self.app.txt_editor.delete("1.0", tk.END)
        self.app.txt_editor.insert(tk.END, self.test_code)
        self.app.compile_and_load()

        # Execute one step
        initial_cycle = self.app.cpu.clock_cycle
        self.app.step_cpu()

        # Checks
        self.assertEqual(
            self.app.cpu.clock_cycle,
            initial_cycle + 1,
            "Cycle count must increase by 1.",
        )

        # Check if UI Label updated
        cycle_text = self.app.lbl_cycle.cget("text")
        self.assertIn(
            str(initial_cycle + 1),
            cycle_text,
            "Cycle text in UI must update correctly.",
        )
        print("✅ Step function advances the CPU correctly.")

    def test_reset_simulation(self):
        """Tests the Reset functionality."""
        print("\n--- Test 4: Reset Function ---")

        # Load code and run a few steps
        self.app.txt_editor.delete("1.0", tk.END)
        self.app.txt_editor.insert(tk.END, self.test_code)
        self.app.compile_and_load()
        self.app.step_cpu()
        self.app.step_cpu()

        # Ensure cycle increased
        self.assertGreater(self.app.cpu.clock_cycle, 0)

        # Perform Reset
        self.app.reset_cpu()

        # Checks
        self.assertEqual(
            self.app.cpu.clock_cycle, 0, "Cycle count must be 0 after reset."
        )
        print("✅ Reset function works successfully.")


if __name__ == "__main__":
    unittest.main()
