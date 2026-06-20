from llms.student_model import StudentModel

model = StudentModel()
code = model.generate(
    task_text="Create a function that takes a list of numbers and returns the sum.",
    mastery=0.0,
)
print(code)
