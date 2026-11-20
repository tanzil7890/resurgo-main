#!/bin/bash
# export "RESURGO_*" env vars, and print cluster info.

nodes=$(scontrol show hostnames "$SLURM_JOB_NODELIST")
nodes_array=($nodes)
head_node=${nodes_array[0]}

export RESURGO_NUM_NODES=${SLURM_JOB_NUM_NODES}
export RESURGO_TOTAL_NUM_GPUS=$((${RESURGO_NUM_NODES} * ${SLURM_GPUS_ON_NODE}))
export RESURGO_MASTER_ADDR=$(srun --nodes=1 --ntasks=1 -w "$head_node" hostname --ip-address)

echo
echo "------------------------------------------"
echo "Slurm job ID: ${SLURM_JOB_ID}"
echo "Slurm job name: ${SLURM_JOB_NAME}"
echo "Slurm task PID: ${SLURM_TASK_PID}"
echo "Job start time: $(date -d @"${SLURM_JOB_START_TIME}")"
echo "Slurm job nodelist: ${SLURM_JOB_NODELIST}"
echo "Current dir: $(pwd)"
echo
echo "Head node: ${head_node}"
echo "Master address: ${RESURGO_MASTER_ADDR}"
echo "Number of nodes: ${RESURGO_NUM_NODES}"
echo "Number of tasks per node: $((SLURM_NTASKS / SLURM_JOB_NUM_NODES))"
echo "Number of CPUs per node: ${SLURM_CPUS_ON_NODE}"
echo "Number of GPUs per node: ${SLURM_GPUS_ON_NODE}"
echo "CUDA_VISIBLE_DEVICES: ${CUDA_VISIBLE_DEVICES}"

if [[ -z "${RESURGO_MASTER_ADDR}" ]]; then
    echo "Master address is empty!"
    exit 1
fi

echo "------------------------------------------"
echo
