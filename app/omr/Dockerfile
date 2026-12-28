# The official GoCV image
FROM ghcr.io/hybridgroup/opencv:4.13.0

ENV GOPATH=/go

#
# Build the app
#

WORKDIR /app

# Fetch and compile the big libraries on their own, so a change to our code doesn't repeat it.
COPY go.mod go.sum ./
RUN go mod download && go build gocv.io/x/gocv github.com/gen2brain/go-fitz modernc.org/sqlite

COPY . .
RUN go build -o /build/omr .

#
# Run the app
#

ENTRYPOINT ["/build/omr"]
CMD ["serve"]
