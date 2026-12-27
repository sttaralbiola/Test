FROM python:3.12-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends \
    git cmake g++ libc6-dev ninja-build ca-certificates
WORKDIR /app
COPY bot.zip .
RUN python -m zipfile -e bot.zip . && rm bot.zip && python build_luau.py --portable

FROM python:3.12-slim
WORKDIR /app
COPY --from=build /app .
RUN chmod +x bin/luau bin/luau-ast && pip install --no-cache-dir -r requirements.txt
CMD ["python", "-u", "bot.py"]
