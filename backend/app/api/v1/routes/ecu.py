from fastapi import APIRouter, HTTPException
from app.dtos.ecu import EcuConnectRequest, EcuStatusResponse, EcuPortsResponse, EcuStatusData
from app.ecu.connection.uart_client import uart_manager

router = APIRouter()

@router.get("/ports", response_model=EcuPortsResponse)
def get_ports():
    try:
        ports = uart_manager.get_ports()
        return EcuPortsResponse(success=True, ports=ports)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status", response_model=EcuStatusResponse)
def get_status():
    status_dict = uart_manager.get_status()
    status_data = EcuStatusData(**status_dict)
    return EcuStatusResponse(success=True, status=status_data)

@router.post("/connect")
def connect(req: EcuConnectRequest):
    try:
        uart_manager.connect(req.port, req.baudrate)
        return {"success": True, "message": "Connected successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Connection failed: {str(e)}")

@router.post("/disconnect")
def disconnect():
    try:
        uart_manager.disconnect()
        return {"success": True, "message": "Disconnected successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
