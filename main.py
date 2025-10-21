import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types
from functions.get_files_info import schema_get_files_info
from functions.get_file_content import schema_get_file_content
from functions.write_file import schema_write_file
from functions.run_python_file import schema_run_python_file

load_dotenv()
api_key = os.environ.get("GEMINI_API_KEY")


def call_function(function_call_part, verbose=False):
    # Imprimir según verbose
    if verbose:
        print(f"Calling function: {function_call_part.name}({function_call_part.args})")
    else:
        print(f" - Calling function: {function_call_part.name}")

    # Importar las funciones reales
    from functions.get_files_info import get_files_info
    from functions.get_file_content import get_file_content
    from functions.write_file import write_file
    from functions.run_python_file import run_python_file

    # Diccionario de funciones disponibles
    available_function_calls = {
        "get_files_info": get_files_info,
        "get_file_content": get_file_content,
        "write_file": write_file,
        "run_python_file": run_python_file,
    }

    function_name = function_call_part.name

    # Verificar si la función existe
    if function_name not in available_function_calls:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_name,
                    response={"error": f"Unknown function: {function_name}"},
                )
            ],
        )

    # Preparar los argumentos (agregar working_directory)
    function_args = dict(function_call_part.args)
    function_args["working_directory"] = "./calculator"

    # Llamar la función
    function_to_call = available_function_calls[function_name]
    function_result = function_to_call(**function_args)

    # Retornar el resultado como types.Content
    return types.Content(
        role="tool",
        parts=[
            types.Part.from_function_response(
                name=function_name,
                response={"result": function_result},
            )
        ],
    )


# Verificar si se proporcionó un prompt
if len(sys.argv) < 2:
    print("Error: Please provide a prompt as a command line argument")
    sys.exit(1)

# Obtener el prompt del argumento
user_prompt = sys.argv[1]

# Detectar si el flag --verbose está presente
verbose = "--verbose" in sys.argv

# Imprimir el prompt si es verbose
if verbose:
    print(f"User prompt: {user_prompt}")

# System prompt
system_prompt = """
You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

- List files and directories
- Read file contents
- Execute Python files with optional arguments
- Write or overwrite files

All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
"""

# Lista de funciones disponibles
available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info,
        schema_get_file_content,
        schema_write_file,
        schema_run_python_file,
    ]
)

# Crear lista de mensajes
messages = [
    types.Content(role="user", parts=[types.Part(text=user_prompt)]),
]

client = genai.Client(api_key=api_key)

# NUEVO: Loop agentico (máximo 20 iteraciones)
max_iterations = 20

try:
    for iteration in range(max_iterations):
        # Llamar a generate_content con todos los mensajes
        response = client.models.generate_content(
            model="gemini-2.0-flash-001",
            contents=messages,
            config=types.GenerateContentConfig(
                tools=[available_functions],
                system_instruction=system_prompt
            ),
        )

        # Agregar la respuesta del modelo a los mensajes
        for candidate in response.candidates:
            messages.append(candidate.content)

        # Verificar si hay function calls o texto
        has_function_calls = False

        if response.candidates[0].content.parts:
            for part in response.candidates[0].content.parts:
                # Si hay un function call, ejecutarlo
                if part.function_call:
                    has_function_calls = True
                    function_call_result = call_function(part.function_call, verbose)

                    # Verificar que el resultado tenga la estructura correcta
                    if not function_call_result.parts or not function_call_result.parts[0].function_response:
                        raise Exception("Function call did not return expected response structure")

                    # Imprimir el resultado si es verbose
                    if verbose:
                        print(f"-> {function_call_result.parts[0].function_response.response}")

                    # Agregar el resultado de la función a los mensajes
                    messages.append(function_call_result)

        # Si no hay function calls, verificar si hay respuesta final de texto
        if not has_function_calls:
            if response.text:
                print("Final response:")
                print(response.text)
                break
            else:
                # No hay function calls ni texto, algo salió mal
                print("No function calls or text response received.")
                break

        # Si llegamos a la última iteración, avisar
        if iteration == max_iterations - 1:
            print(f"Reached maximum iterations ({max_iterations})")

except Exception as e:
    print(f"Error during execution: {e}")

# Conteo de tokens (solo si es verbose)
if verbose:
    print(f"Prompt tokens: {response.usage_metadata.prompt_token_count}")
    print(f"Response tokens: {response.usage_metadata.candidates_token_count}")


def main():
    print("Hello from bambi-ai!")


if __name__ == "__main__":
    main()
