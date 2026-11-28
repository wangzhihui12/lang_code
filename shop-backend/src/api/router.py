from fastapi import APIRouter

from src.api.v1 import  (auth_router)
    
router = APIRouter(prefix='/api')
router.include_router(auth_router)