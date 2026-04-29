from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from ..core.security import ALGORITHM, SECRET_KEY
from ..schemas.token import TokenData
from ..domain.user.use_case.get_user import GetUserUseCase

reusable_oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_current_user(
        token: str = Depends(reusable_oauth2),
        get_user_use_case: GetUserUseCase = Depends()
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        token_data = TokenData(user_id=int(user_id))
    except (JWTError, ValueError):
        raise credentials_exception

    user = await get_user_use_case.execute(user_id=token_data.user_id)
    if user is None:
        raise credentials_exception
    return user