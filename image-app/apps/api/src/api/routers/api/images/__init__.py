from fastapi import HTTPException, params
from mistralai_capabilities.apps.caller import serving_token


def require_caller() -> None:
    if not serving_token():
        raise HTTPException(status_code=401, detail="Connexion Mistral requise.")


dependencies: tuple[params.Depends, ...] = (params.Depends(require_caller),)
