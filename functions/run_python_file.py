import os
import subprocess
from google.genai import types


def run_python_file(working_directory, file_path, args=[]):

    full_path = os.path.join(working_directory, file_path)


    abs_full_path = os.path.abspath(full_path)
    abs_working_directory = os.path.abspath(working_directory)


    if not abs_full_path.startswith(abs_working_directory):
        return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'


    if not os.path.exists(abs_full_path):
        return f'Error: File "{file_path}" not found.'


    if not file_path.endswith(".py"):
        return f'Error: "{file_path}" is not a Python file.'

    # Paso 6: Ejecutar el archivo Python (NUEVO - lo más importante!)
    try:
        # Construir el comando: python + archivo + argumentos
        command = ["python", abs_full_path] + args

        # Ejecutar con subprocess
        completed_process = subprocess.run(
            command,
            capture_output=True,      # Captura stdout y stderr
            text=True,                # Devuelve strings en vez de bytes
            timeout=30,               # Timeout de 30 segundos
            cwd=abs_working_directory # Working directory para la ejecución
        )

        # Paso 7: Formatear la salida (NUEVO)
        output_parts = []


        if completed_process.stdout:
            output_parts.append(f"STDOUT:\n{completed_process.stdout}")


        if completed_process.stderr:
            output_parts.append(f"STDERR:\n{completed_process.stderr}")


        if not output_parts:
            output_parts.append("No output produced.")


        if completed_process.returncode != 0:
            output_parts.append(f"Process exited with code {completed_process.returncode}")

        return "\n".join(output_parts)

    except subprocess.TimeoutExpired:
        return f"Error: executing Python file: Process timed out after 30 seconds"
    except Exception as e:
        return f"Error: executing Python file: {e}"


# Schema para el LLM
schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Executes a Python file with optional command-line arguments, constrained to the working directory. Has a 30-second timeout.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the Python file to execute, relative to the working directory.",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                description="Optional command-line arguments to pass to the Python file.",
                items=types.Schema(type=types.Type.STRING),
            ),
        },
        required=["file_path"],
    ),
)
