#!/usr/bin/env bash
# MicroDuck 모델 파일(MJCF .xml + USD)을 다시 받는 스크립트
# 실행: 호스트 터미널에서  bash download_microduck_models.sh
set -e

# 1) MJCF(.xml): Pollen Robotics 공식 저장소 -> ~/microduck_rl
if [ -d "$HOME/microduck_rl/.git" ]; then
  echo "[XML] ~/microduck_rl 이 이미 있어서 최신으로 업데이트합니다"
  git -C "$HOME/microduck_rl" pull --ff-only
else
  git clone --depth 1 https://github.com/pollen-robotics/microduck_rl.git "$HOME/microduck_rl"
fi
echo "[XML] 위치: $HOME/microduck_rl/src/mjlab_microduck/robot/microduck/"

# 2) USD: NVIDIA Isaac Lab 공개 서버 -> ~/microduck_usd
BASE=https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/IsaacLab/Robots/PollenRobotics/MicroDuck
mkdir -p "$HOME/microduck_usd"
for f in microduck_walk microduck_walk_backlash microduck_allcollisions microduck_allcollisions_backlash microduck_fullcontact microduck_rollers; do
  if [ -s "$HOME/microduck_usd/$f.usd" ]; then
    echo "[USD] $f.usd 이미 있음 (건너뜀)"
  else
    wget -q --show-progress -O "$HOME/microduck_usd/$f.usd" "$BASE/$f.usd"
  fi
done
echo "[USD] 위치: $HOME/microduck_usd/"
ls -lh "$HOME/microduck_usd"/*.usd
ls "$HOME/microduck_rl/src/mjlab_microduck/robot/microduck/"robot_*.xml
