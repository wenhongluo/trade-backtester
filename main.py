from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from logic import run_backtest

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class BacktestRequest(BaseModel):
    symbol: str
    entry_date: str
    target_percent: float
    max_hold_days: int

@app.get("/")
def read_root():
    return {"status": "ok"}

@app.post("/api/backtest")
def backtest_trade(request: BacktestRequest):
    try:
        result = run_backtest(
            symbol=request.symbol,
            entry_date=request.entry_date,
            target_percent=request.target_percent,
            max_hold_days=request.max_hold_days
        )
        if "error" in result:
             raise HTTPException(status_code=400, detail=result["error"])
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
