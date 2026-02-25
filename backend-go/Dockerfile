# Build stage
FROM golang:1.22-alpine AS builder

WORKDIR /app
COPY go.mod ./
# Only download dependencies if go.sum exists (handled by go mod tidy later if not)
# RUN if [ -f go.sum ]; then go mod download; fi

COPY . .
RUN go mod tidy
RUN CGO_ENABLED=0 GOOS=linux go build -o main .

# Run stage
FROM alpine:latest
WORKDIR /app
# Install timezone data
RUN apk add --no-cache tzdata

COPY --from=builder /app/main .

EXPOSE 8080
CMD ["./main"]
