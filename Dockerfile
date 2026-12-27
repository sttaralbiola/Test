FROM python:3.12-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends \
    git cmake g++ libc6-dev ninja-build ca-certificates
WORKDIR /app
# Only build_luau.py is needed here, so code changes reuse the cached Luau build.
COPY build_luau.py .
RUN python build_luau.py --portable

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=build /app/bin/luau /app/bin/luau-ast bin/
CMD ["python", "-u", "bot.py"]
