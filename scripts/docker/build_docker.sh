#!/bin/bash
# Script to build the docker image and push it to the docker hub.

set -xe

RESURGO_TAG=resurgo:latest

echo "Building image..."
docker build -t $RESURGO_TAG .

echo "Running basic tests..."
docker run --rm $RESURGO_TAG resurgo env

# echo "Pushing docker image"
# docker push $DOCKER_HUB/$RESURGO_TAG

echo "Build complete!"
