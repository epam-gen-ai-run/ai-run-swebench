#!/bin/bash

#ssh -i "epm-cdme-swe-bench-key-pair" ec2-user@ec2-3-127-166-254.eu-central-1.compute.amazonaws.com
#
#python3.9 -m swebench.harness.run_evaluation --predictions_path /home/ec2-user/train-1.jsonl --max_workers 4 --run_id validate-dev_train-1 --dataset_name princeton-nlp/SWE-bench_Lite --split dev

# Check if the correct number of arguments are passed
if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <predictions file>"
    exit 1
fi

# Define variables
echo "Initializing script variables..."
REMOTE_HOST="ec2-user@ec2-3-127-166-254.eu-central-1.compute.amazonaws.com"
KEY_PATH="epm-cdme-swe-bench-key-pair"
REMOTE_DIR="/home/ec2-user"
PREDICTIONS_FILE_PATH=$1
PREDICTIONS_FILE_NAME=$(basename "$PREDICTIONS_FILE_PATH")
LOGS_DIR="$REMOTE_DIR/SWE-bench/logs"
# Use parameter expansion to remove the .jsonl extension from PREDICTIONS_FILE for RUN_ID
RUN_ID="${PREDICTIONS_FILE_NAME%.jsonl}"
DATASET_NAME="princeton-nlp/SWE-bench_Verified"
SPLIT="test"
LOCAL_DIR=$(pwd)

STRICT_HKC="-o StrictHostKeyChecking=no"

# Displaying the predictions file name and run ID
echo "Predictions file path set to: $PREDICTIONS_FILE_PATH"
echo "Predictions file name set to: $PREDICTIONS_FILE_NAME"
echo "Run ID derived from predictions file: $RUN_ID"

# Check if the SSH key file exists
echo "Checking SSH key file..."
if [ ! -f "$KEY_PATH" ]; then
  echo "Error: SSH key file at '$KEY_PATH' does not exist."
  exit 1
fi

key_permissions=$(stat -f "%Lp" "$KEY_PATH")
if [ "$key_permissions" != "400" ]; then
  echo "Warning: SSH key file permissions are not set to 400. Attempting to set permissions to 400."
  chmod 400 "$KEY_PATH"
  if [ $? -ne 0 ]; then
    echo "Error: Failed to set SSH key file permissions to 400."
    exit 1
  fi
  echo "Permissions for SSH key file '$KEY_PATH' have been set to 400."
fi

echo "Attempting to connect to EC2 instance via SSH to verify if it's accessible..."
if ssh -i "$KEY_PATH" $STRICT_HKC -p 22 $REMOTE_HOST "echo 'SSH to EC2 instance successful.'"; then
  echo "Successfully connected to EC2 instance via SSH."
else
  echo "Failed to connect to EC2 instance via SSH."
  exit 1
fi

# Check if the predictions file exists
echo "Checking the predictions file..."
if [ ! -f "$PREDICTIONS_FILE_PATH" ]; then
  echo "Error: Predictions file '$PREDICTIONS_FILE_PATH' does not exist."
  exit 1
fi

# Check if logs folder exists and remove it
echo "Preparing remote environment..."
ssh $STRICT_HKC -i "$KEY_PATH" "$REMOTE_HOST" "if [ -d $LOGS_DIR ]; then rm -rf $LOGS_DIR; fi"

# Copy predictions file to remote host
echo "Copying predictions file to remote host..."
scp $STRICT_HKC -i "$KEY_PATH" "$PREDICTIONS_FILE_PATH" "$REMOTE_HOST:$REMOTE_DIR/$PREDICTIONS_FILE_NAME"

# Execute the evaluation script on the remote host
echo "Setting up the remote host environment for evaluation..."
ssh $STRICT_HKC -i "$KEY_PATH" "$REMOTE_HOST" "\
if [ ! -d $REMOTE_DIR/SWE-bench ]; then \
  git clone https://github.com/princeton-nlp/SWE-bench.git $REMOTE_DIR/SWE-bench && \
  cd $REMOTE_DIR/SWE-bench && \
  python3.9 -m venv venv && \
  . venv/bin/activate && \
  pip install -e .; \
fi"

echo "Running evaluation on the remote host..."
ssh $STRICT_HKC -i "$KEY_PATH" "$REMOTE_HOST" "\
cd $REMOTE_DIR/SWE-bench && \
. venv/bin/activate && \
python3.9 -m swebench.harness.run_evaluation --predictions_path $REMOTE_DIR/$PREDICTIONS_FILE_NAME --max_workers 4 --run_id $RUN_ID --dataset_name $DATASET_NAME --split $SPLIT"

# Copy logs and results back to local machine
echo "Copying logs and results back to local machine..."
scp $STRICT_HKC -i "$KEY_PATH" "$REMOTE_HOST:$REMOTE_DIR/SWE-bench/CodeMie.$RUN_ID.json" "$LOCAL_DIR/"
scp $STRICT_HKC -i "$KEY_PATH" -r "$REMOTE_HOST:$LOGS_DIR" "$LOCAL_DIR/logs-$RUN_ID"

# Remove logs and results from remote host
echo "Cleaning up remote host..."
ssh $STRICT_HKC -i "$KEY_PATH" "$REMOTE_HOST" "rm -rf $LOGS_DIR && rm -f $REMOTE_DIR/SWE-bench/CodeMie.$RUN_ID.json"

echo "Script execution complete."
