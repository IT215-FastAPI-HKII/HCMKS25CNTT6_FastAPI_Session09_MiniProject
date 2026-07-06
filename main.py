from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum
from typing import Optional
from fastapi.responses import JSONResponse


app = FastAPI()

class Status(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"

tasks_db = [
    {
        "id": 1,
        "title": "Thiết kế Database",
        "description": "Thiết kế cơ sở dữ liệu",
        "assignee": "An",
        "priority": 1,
        "status": "todo",
        "created_at": datetime.now().isoformat(),
        "internal_notes": "Admin only",
    }
]

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    description: str
    assignee: str = Field(..., min_length=2)
    priority: int = Field(..., ge=1, le=5)

class TaskUpdate(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    description: str
    assignee: str = Field(..., min_length=2)
    priority: int = Field(..., ge=1, le=5)
    status: Status

class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    assignee: str
    priority: int
    status: Status
    created_at: str

@app.exception_handler(HTTPException)
def http_exception_handler(request: Request, exc: HTTPException):
    message = str(exc.detail)
    error_code_detail = "HTTPException"

    if exc.status_code == 400 and "tiêu đề" in message.lower():
        message = "Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!"
        error_code_detail = "ERR-TASK-01: Task conflict: Title field values duplicates an existing record in the temporary database storage."
    elif exc.status_code == 404:
        message = "Lỗi: Không tìm thấy ID công việc yêu cầu trong hệ thống!"
        error_code_detail = "ERR-TASK-04: Resource missing error: Target task entity parameter [task_id] can not be located within current active database scope."
    elif exc.status_code == 422:
        message = "Lỗi: Dữ liệu đầu vào sai định dạng hoặc thiếu trường bắt buộc!"
        error_code_detail = "ERR-VAL-422: Gateway validation error: Input json parameters datatype hints mismatch or core required fields missing."

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "statusCode": exc.status_code,
            "message": message,
            "data": None,
            "error": error_code_detail,
            "timestamp": datetime.now().isoformat(),
            "path": request.url.path,
        },
    )

@app.post("/tasks", status_code=201)
def create_task(task_data: TaskCreate, request: Request):
    for task in tasks_db:
        if task["title"].strip().lower() == task_data.title.strip().lower():
            raise HTTPException(status_code=400, detail="tiêu đề công việc này đã tồn tại")

    max_id = max([t["id"] for t in tasks_db]) if tasks_db else 0
    new_id = max_id + 1

    new_task = {
        "id": new_id,
        "title": task_data.title,
        "description": task_data.description,
        "assignee": task_data.assignee,
        "priority": task_data.priority,
        "status": "todo",
        "created_at": datetime.now().isoformat(),
        "internal_notes": "Admin only",
    }
    tasks_db.append(new_task)
    
    return JSONResponse(
        status_code=201,
        content={
            "statusCode": 201,
            "message": "Tạo mới công việc nhóm thành công!",
            "data": TaskResponse(**new_task).dict(),
            "error": None,
            "timestamp": datetime.now().isoformat(),
            "path": request.url.path,
        },
    )

@app.get("/tasks/{task_id}")
def get_task_detail(task_id: int, request: Request):
    target_task = None
    
    for task in tasks_db:
        if task["id"] == task_id:
            target_task = task
            break
            
    if not target_task:
        raise HTTPException(status_code=404, detail="Không tìm thấy ID công việc")
    
    return JSONResponse(
        status_code=200,
        content={
            "statusCode": 200,
            "message": "Lấy chi tiết thông tin công việc thành công!",
            "data": TaskResponse(**target_task).dict(),
            "error": None,
            "timestamp": datetime.now().isoformat(),
            "path": request.url.path,
        },
    )

@app.get("/tasks/search")
def search_tasks(request: Request, keyword: Optional[str] = None, status: Optional[Status] = None):
    results = []
    
    for task in tasks_db:
        match_keyword = True
        if keyword:
            search_term = keyword.lower()
            match_keyword = (search_term in task["title"].lower()) or (search_term in task["assignee"].lower())
        
        match_status = True
        if status:
            match_status = task["status"] == status.value
            
        if match_keyword and match_status:
            results.append(TaskResponse(**task).dict())
            
    return JSONResponse(
        status_code=200,
        content={
            "statusCode": 200,
            "message": "Tìm kiếm và lọc danh sách công việc thành công!",
            "data": {"total": len(results), "tasks": results},
            "error": None,
            "timestamp": datetime.now().isoformat(),
            "path": request.url.path,
        },
    )

@app.put("/tasks/{task_id}")
def update_task(task_id: int, task_data: TaskUpdate, request: Request):
    target_idx = -1
    
    for idx, task in enumerate(tasks_db):
        if task["id"] == task_id:
            target_idx = idx
            break
            
    if target_idx == -1:
        raise HTTPException(status_code=404, detail="Không tìm thấy ID công việc")
        
    tasks_db[target_idx]["title"] = task_data.title
    tasks_db[target_idx]["description"] = task_data.description
    tasks_db[target_idx]["assignee"] = task_data.assignee
    tasks_db[target_idx]["priority"] = task_data.priority
    tasks_db[target_idx]["status"] = task_data.status.value
    
    return JSONResponse(
        status_code=200,
        content={
            "statusCode": 200,
            "message": "Cập nhật tiến độ và nội dung công việc thành công!",
            "data": TaskResponse(**tasks_db[target_idx]).dict(),
            "error": None,
            "timestamp": datetime.now().isoformat(),
            "path": request.url.path,
        },
    )

@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    target_idx = -1
    
    for idx, task in enumerate(tasks_db):
        if task["id"] == task_id:
            target_idx = idx
            break
            
    if target_idx == -1:
        raise HTTPException(status_code=404, detail="Không tìm thấy ID công việc")
        
    tasks_db.pop(target_idx)
    return None