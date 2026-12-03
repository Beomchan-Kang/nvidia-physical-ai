# MicroDuck을 Isaac Sim / Isaac Lab에서 다루기

> Pollen Robotics / Hugging Face의 소형 이족 로봇 **MicroDuck**을 Ubuntu 24.04의 Isaac Sim 5.1과 Isaac Lab(`exp/microduck` 브랜치)에서 열고, 사전학습 정책을 재생하고, PhysX에서 세워 본 기록입니다.
> 작성일: 2026-12-03 · 환경: LEO-PC, RTX 5070 Ti Laptop (VRAM 12GB), NVIDIA 드라이버 580

---

## 0. 한눈에 보기

| 하고 싶은 것 | 쓰는 도구 | 핵심 명령/파일 |
|---|---|---|
| 로봇 모양 보기 | Isaac Sim 5.1 | `microduck_walk.usd` 열기 |
| Isaac Sim(PhysX)에서 세워 두기 | Isaac Sim 5.1 + 변환 스크립트 | `microduck_physx_fix.py` → `microduck_scene.usda` |
| 걷기·공차기 등 정책 재생 | Isaac Lab + Newton | `uv run isaaclab play ...` |
| 직접 학습 | Isaac Lab + Newton | `uv run isaaclab train ...` |

### 터미널 표기

| 표기 | 의미 |
|---|---|
| 🖥️ **호스트** `leo@LEO-PC:~$` | Ubuntu에서 그냥 연 터미널 |
| 🖥️ **호스트** `leo@LEO-PC:~/IsaacLab$` | `cd ~/IsaacLab` 한 다음의 터미널 |
| 🖱️ **Isaac Sim GUI** | Isaac Sim 창에서 마우스로 하는 작업 |

이 노트의 명령은 전부 **호스트**에서 실행해요. Isaac ROS 컨테이너는 쓰지 않아요.

---

## 1. 전체 구조: 프로그램 세 개는 서로 독립적이에요

```
┌──────────────────────────┐   ┌─────────────────────────────────┐   ┌──────────────────────────┐
│ Isaac Sim 5.1            │   │ Isaac Lab (exp/microduck)       │   │ microduck_rl (Pollen)    │
│ ~/nvidia_dli/isaacsim    │   │ ~/IsaacLab                      │   │ ~/microduck_rl           │
│ 물리엔진: PhysX          │   │ 물리엔진: Newton (MJWarp)       │   │ 물리엔진: MuJoCo (mjlab) │
│ 용도: USD 보기·장면 구성 │   │ 용도: RL 학습·정책 재생         │   │ 용도: 원본 학습 코드     │
│ 모터 모델: PD 드라이브   │   │ 모터 모델: BAM 서보 모델        │   │ 모델 파일: MJCF(.xml)    │
└──────────────────────────┘   └─────────────────────────────────┘   └──────────────────────────┘
```

- Isaac Lab main / `exp/microduck`는 설치된 Isaac Sim 5.1을 **쓰지 않아요**. `uv`가 필요한 패키지를 `~/IsaacLab/.venv`에 따로 받아요.
- `--extra isaacsim`을 붙이면 Isaac Lab이 Isaac Sim **6.2**를 따로 받아요. 5.1과는 별개예요.
- **BAM 서보 모델**은 전압, 마찰, 명령 지연(3~6스텝), 배터리 전압 강하까지 시뮬레이션해요. 실제 Dynamixel XL330 서보를 흉내 내는 모델이고, Newton에만 있어요. 그래서 USD 안의 PhysX 드라이브 값(stiffness/damping)이 0으로 비어 있어요.

---

## 2. Isaac Sim 5.1에서 로봇 모델 열기

### 2-1. 방법 A: MJCF 임포트 (비추천)

`~/microduck_rl/src/mjlab_microduck/robot/microduck/robot_walk.xml`을 File → Import로 열면 이 에러가 나요.

```
[Error] [isaacsim.asset.importer.mjcf.plugin] *** Can only handle one top level default at the moment!
```

- 원인: `robot_walk.xml`에는 최상위 `<default>` 블록이 3개 있는데, Isaac Sim 5.1의 MJCF 임포터는 1개만 처리해요.
- 우회: `flatten_mjcf_defaults.py`로 기본값을 각 요소에 풀어 쓴 `robot_walk_flat.xml`을 만들어 임포트해요.

### 2-2. 방법 B: NVIDIA 공식 USD 열기 ⭐ (추천)

Isaac Lab의 `isaaclab_assets/robots/microduck.py`가 가리키는 USD 파일이에요. 메시 75개와 머티리얼이 파일 하나에 다 들어 있어요(7.5MB).

🖥️ 호스트 `leo@LEO-PC:~$`

```bash
mkdir -p ~/microduck_usd
```

```bash
cd ~/microduck_usd && wget https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/IsaacLab/Robots/PollenRobotics/MicroDuck/microduck_walk.usd
```

같은 폴더에 다른 버전도 있어요. 파일 이름만 바꿔서 받으면 돼요.

| 파일 | 차이 |
|---|---|
| `microduck_walk.usd` | 걷기용 기본 모델 (다리·발 충돌체만) |
| `microduck_walk_backlash.usd` | 서보마다 ±1° 기어 유격 관절 추가 |
| `microduck_allcollisions.usd` | 몸통·엉덩이·머리 충돌체 추가 (넘어짐, 공차기용) |
| `microduck_fullcontact.usd`, `microduck_rollers.usd` | 전신 접촉, 바퀴(롤러) 버전 |

🖱️ Isaac Sim GUI: File → Open → `~/microduck_usd/microduck_walk.usd` → Stage에서 `/microduck` 선택 → 뷰포트에서 **F 키** (로봇이 약 25cm라 F로 확대해야 보여요)

---

## 3. 문제: Play를 누르면 서지 못하고 넘어짐 (PhysX)

### 3-1. 증상

공식 USD를 Isaac Sim 5.1에서 열고 Ground Plane을 추가한 다음 Play를 누르면, 로봇이 바닥에 박히거나 넘어지고 이런 경고가 반복돼요.

```
Physics USD Load: PhysicsUSD: CreateJoint - no bodies defined at body0 and body1,
joint prim: /microduck/Geometry/trunk_base/yaw2roll/hip_l/upper_leg_left/left_hip_pitch
```

Stage에는 `NewtonActuator` 타입 prim 14개도 보여요. Isaac Sim 5.1은 이 타입을 모르지만 무시해도 돼요.

### 3-2. 원인 세 가지

`usd-core`(pxr 파이썬 라이브러리)로 USD를 직접 열어서 확인한 결과예요.

**① 링크(rigid body)가 서로 중첩돼 있어요** ← 경고의 직접 원인

```
/microduck/Geometry/trunk_base            ← RigidBody (몸통, ArticulationRoot)
  └ yaw2roll                              ← RigidBody (왼쪽 엉덩이 yaw)
      └ hip_l                             ← RigidBody
          └ upper_leg_left                ← RigidBody (허벅지)
              └ leg                       ← RigidBody (정강이)
                  └ ankle_left            ← RigidBody (발)
```

- 링크 15개가 모두 부모 링크의 **자식**으로 들어 있어요. Newton은 이 구조를 읽지만, Isaac Sim 5.1의 PhysX는 RigidBody 안에 들어 있는 RigidBody를 별도 몸체로 만들지 않아요.
- 그래서 `left_hip_roll`(yaw2roll → hip_l)처럼 **양쪽 몸체가 모두 중첩된 관절**은 연결할 몸체가 없어서 `no bodies defined at body0 and body1` 경고가 나요.
- 반대로 `left_hip_yaw`(trunk_base → yaw2roll)는 한쪽이 최상위 몸통이라 경고 목록에 없어요. 경고가 뜬 관절과 안 뜬 관절이 이 규칙과 정확히 맞아요.
- 결과적으로 관절이 거의 만들어지지 않아서 로봇이 관절 없는 덩어리처럼 움직여요.

**② 관절 드라이브가 비어 있어요**

| 속성 | 값 |
|---|---|
| `drive:angular:physics:stiffness` | 0 |
| `drive:angular:physics:damping` | 0 |
| `drive:angular:physics:maxForce` | 0.96 N·m |
| `physxJoint:armature` | 0.0018 |

관절이 제대로 생겨도 stiffness가 0이면 다리에 힘이 없어서 주저앉아요.

**③ 로봇 원점이 몸통 중심이에요**

- 원점(0,0,0)이 몸통 안에 있고, 발바닥은 원점보다 약 **10.7cm 아래**에 있어요(바운딩 박스 z 최소값 −0.1065m).
- Ground Plane은 z=0이라 그대로 Play하면 다리가 바닥 속에 박힌 채로 시작해서 튕기거나 넘어져요.
- Isaac Lab도 그래서 로봇을 `pos=(0.0, 0.0, 0.125)`, 즉 12.5cm 위에서 생성해요.

추가로, 스크린샷처럼 Ground Plane을 `/microduck` **안에**(`/microduck/GroundPlane`) 만들면 로봇 파일 자체가 바뀌어요. 바닥은 로봇 밖(`/World`)에 두는 게 좋아요.

### 3-3. 해결: 변환 스크립트 `microduck_physx_fix.py`

같은 폴더의 [`microduck_physx_fix.py`](microduck_physx_fix.py)가 아래를 자동으로 해요.

| 하는 일 | 해결하는 문제 |
|---|---|
| 중첩 링크 15개를 `/microduck/Geometry` 바로 아래로 옮김 (월드 위치 그대로) | ① |
| 관절 body0/body1, NewtonActuator 등 경로 참조를 새 위치로 바꿈 | ① |
| ArticulationRootAPI를 `/microduck`으로 옮김 | ① |
| Isaac Lab의 서 있는 자세로 링크를 미리 돌려 둠 (순기구학) | 시작할 때 튀지 않게 |
| 드라이브 stiffness 0.1, damping 0.004, 목표 각도 = 서 있는 자세 | ② |
| 바닥·조명·PhysicsScene이 있는 `microduck_scene.usda` 생성, 로봇을 발바닥이 z=0에 닿는 높이(0.1245m)에 배치 | ③ |

**실행 순서**

0. 🖱️ Isaac Sim GUI: 지금 열려 있는 `microduck_walk.usd`는 **저장하지 말고** 닫아요(File → New → Don't Save). 이미 저장했다면 위 2-2의 `wget`으로 원본을 다시 받으세요.

1. 스크립트를 `~/microduck_usd/microduck_physx_fix.py`로 저장해요. (Claude 앱에서 파일을 열어 내용을 VS Code로 붙여넣기)

🖥️ 호스트 `leo@LEO-PC:~$`

```bash
code ~/microduck_usd/microduck_physx_fix.py
```

2. 변환해요. `uv`가 `usd-core`를 임시로 받아서 실행해요.

🖥️ 호스트 `leo@LEO-PC:~$`

```bash
cd ~/microduck_usd && uv run --no-project --with usd-core python microduck_physx_fix.py microduck_walk.usd
```

이렇게 나오면 성공이에요.

```
링크 15개, 관절 14개, 남은 중첩 링크 0개
관절 프레임 최대 오차 0.000 mm, 로봇 높이 0.1245 m
```

3. 🖱️ Isaac Sim GUI: File → Open → `~/microduck_usd/microduck_scene.usda` → `/World/microduck` 선택 → F 키 → **Play**

> 이 스크립트는 `usd-core`로 결과 파일의 구조(중첩 링크 0개, 끊긴 참조 0개, 관절 프레임 일치, 발 높이)를 검산했어요. 실제 Isaac Sim 5.1 PhysX에서 Play한 결과는 아직 확인 전이에요.

### 3-4. 그래도 흔들리거나 주저앉으면: 드라이브 값 조절

PhysX 각도 드라이브는 **도(degree) 단위**예요.

| 원하는 값 | 변환 |
|---|---|
| 5.7 N·m/rad | 5.7 × π/180 ≈ **0.1 N·m/deg** (기본값) |
| 0.21 N·m·s/rad | 0.21 × π/180 ≈ **0.004 N·m·s/deg** (기본값) |

기본값 계산 예시:
- 로봇 무게 0.74kg, 엉덩이에서 무게중심까지 약 3cm → 중력 토크 ≈ 0.74 × 9.81 × 0.03 ≈ **0.22 N·m**
- stiffness 5.7 N·m/rad이면 0.22 N·m를 버틸 때 처지는 각도 ≈ 0.22 / 5.7 ≈ 0.04 rad ≈ **2.2°**
- 임계 감쇠 c = 2√(k·I) = 2√(5.7 × 0.002) ≈ **0.21 N·m·s/rad** (I는 관절 armature 0.0018 + 링크 관성 근사)

| 증상 | 조절 |
|---|---|
| 무릎이 처지며 주저앉음 | `--stiffness 0.3` |
| 다리가 떨림 | `--damping 0.01` |
| 서 있는 자세 대신 일자 다리로 시작해 보고 싶음 | `--zero-pose` |

🖥️ 호스트 `leo@LEO-PC:~/microduck_usd$`

```bash
uv run --no-project --with usd-core python microduck_physx_fix.py microduck_walk.usd --stiffness 0.3 --damping 0.01
```

다시 실행하면 결과 파일 두 개를 덮어써요. Isaac Sim에서 파일을 다시 열어야 반영돼요.

> PhysX PD 드라이브로 세워 두는 건 "가만히 서 있기"까지예요. **걷게 하려면** BAM 모터 모델로 학습한 정책이 필요하므로 4장의 Isaac Lab에서 재생해요.

---

## 4. Isaac Lab에서 사전학습 정책 재생 (Newton 뷰어)

### 4-1. 준비 (한 번만)

🖥️ 호스트 `leo@LEO-PC:~$`

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```bash
source $HOME/.local/bin/env
```

```bash
cd ~/IsaacLab && git fetch origin exp/microduck && git switch exp/microduck
```

다운로드 타임아웃을 막는 설정(터미널을 열 때마다 자동 적용):

```bash
echo 'export UV_HTTP_TIMEOUT=600 UV_CONCURRENT_DOWNLOADS=2' >> ~/.bashrc && source ~/.bashrc
```

ObstacleAvoidance용 장애물 모델(약 60MB):

```bash
cd ~/IsaacLab && uvx --from huggingface_hub hf download nvidia/simready-assets --repo-type dataset --include "box_cardboard_a01/*" "trashCan_office_black_a03/*" "table_bedside_b01/*" --local-dir assets/simready
```

세 줄이 나와야 정상이에요.

```bash
ls ~/IsaacLab/assets/simready/*/simready_usd/*.usd
```

### 4-2. 실행 명령 모음

아래는 모두 🖥️ 호스트 `leo@LEO-PC:~/IsaacLab$`에서 실행해요. 종료는 **Ctrl+C**예요.

**평지 걷기**

```bash
uv run isaaclab play --task IsaacContrib-Velocity-Flat-MicroDuck --rl_library rsl_rl --checkpoint pretrained --viz newton_gl --num_envs 16
```

**평지 걷기 (backlash: 기어 유격 포함)**

```bash
uv run isaaclab play --task IsaacContrib-Velocity-Flat-MicroDuck --rl_library rsl_rl --checkpoint pretrained --viz newton_gl --num_envs 16 presets=backlash
```

**울퉁불퉁한 지형 걷기**

```bash
uv run isaaclab play --task IsaacContrib-Velocity-Rough-MicroDuck --rl_library rsl_rl --checkpoint pretrained --viz newton_gl --num_envs 16
```

**장애물 피하기 (ObstacleAvoidance)**: 메모리 옵션 + 걷기 정책 고정이 필요해요(4-4 참고)

```bash
uv run isaaclab play --task IsaacContrib-ObstacleAvoidance-Flat-MicroDuck --rl_library rsl_rl --checkpoint pretrained --viz newton_gl --num_envs 64 presets=backlash env.sim.physics.collision_cfg.max_triangle_pairs=5000000 env.sim.physics.collision_cfg.rigid_contact_max=500000 env.actions.joint_pos.policy_path=$HOME/IsaacLab/microduck_walker/policy_flat_backlash.pt
```

**공 차기 (BallKick)**: 체크포인트 URL을 직접 지정

```bash
uv run isaaclab play --task IsaacContrib-BallKick-Flat-MicroDuck --rl_library rsl_rl --viz newton_gl --num_envs 16 --checkpoint https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/IsaacLab/PretrainedCheckpoints/rsl_rl/IsaacMicroDuck-BallKick-Flat-MicroDuck_newtonmjwarp_none_rsl_rl.pt
```

**넘어진 뒤 일어나기 (StandUp)**

```bash
uv run isaaclab play --task IsaacContrib-StandUp-Flat-MicroDuck --rl_library rsl_rl --viz newton_gl --num_envs 16 --checkpoint https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/IsaacLab/PretrainedCheckpoints/rsl_rl/IsaacMicroDuck-StandUp-Flat-MicroDuck_newtonmjwarp_none_rsl_rl.pt
```

### 4-3. 같은 방식으로 실행할 수 있는 다른 동작

`--task`와 URL 파일 이름 **두 군데**를 바꾸면 돼요. URL 앞부분은 모두 `https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/IsaacLab/PretrainedCheckpoints/rsl_rl/`이에요.

| 동작 | `--task` | URL 파일 이름 |
|---|---|---|
| 앉았다 일어서기 | `IsaacContrib-SitStand-Flat-MicroDuck` | `IsaacMicroDuck-SitStand-Flat-MicroDuck_newtonmjwarp_none_rsl_rl.pt` |
| 바닥 물건 집기 자세 | `IsaacContrib-GroundPick-Flat-MicroDuck` | `IsaacMicroDuck-GroundPick-Flat-MicroDuck_newtonmjwarp_none_rsl_rl.pt` |
| 걷다 서기 | `IsaacContrib-VelStand-Flat-MicroDuck` | `IsaacMicroDuck-VelStand-Flat-MicroDuck_newtonmjwarp_none_rsl_rl.pt` |
| 제자리 회전 | `IsaacContrib-Spin-Flat-MicroDuck` | `IsaacMicroDuck-Spin-Flat-MicroDuck_newtonmjwarp_none_rsl_rl.pt` |
| 구르기 | `IsaacContrib-Roulade-Flat-MicroDuck` | `IsaacMicroDuck-Roulade-Flat-MicroDuck_newtonmjwarp_none_rsl_rl.pt` |

- backlash 버전: `presets=backlash`를 추가하고, URL의 `_newtonmjwarp`를 `_backlash_newtonmjwarp`로 바꿔요.
- `size mismatch` 에러가 나면 그 체크포인트는 현재 코드와 관측값 크기가 달라서 쓸 수 없어요.
- `Velocity-..._recovery` 체크포인트는 코드에 `recovery` 프리셋이 없어서 실행할 수 없어요.

### 4-4. 만났던 에러와 해결법

| 에러 메시지 | 원인 | 해결 |
|---|---|---|
| `Command 'uv' not found` | uv 미설치 | 4-1의 설치 스크립트 |
| `Failed to download nvidia-cusparse ... operation timed out` | 큰 파일을 동시에 받다 30초 타임아웃 | `UV_HTTP_TIMEOUT=600 UV_CONCURRENT_DOWNLOADS=2` |
| `FileNotFoundError ... assets/simready/...usd` | 장애물 모델이 없음 | 4-1의 `hf download` |
| `Failed to allocate 2560000008 bytes on device 'cuda:0'` | 로봇 16,000대 기준으로 충돌 버퍼를 미리 잡음 (12GB 부족) | `env.sim.physics.collision_cfg.max_triangle_pairs=5000000`, `...rigid_contact_max=500000` |
| `The size of tensor a (61) must match ... (1343)` | play가 공용 `exported/policy.pt`를 상위 정책(1343차원)으로 덮어써서, 하위 걷기 정책(61차원) 자리에 엉뚱한 파일이 들어감 | `env.actions.joint_pos.policy_path=`로 별도 걷기 정책 파일 지정 |
| `Preset 'newton' is deprecated` | 이름 변경 | `--viz newton_gl` |
| `solver iterations limit reached` (BallKick) | 공-발 접촉 계산이 10번 안에 수렴 못 함 | 경고일 뿐, 재생은 계속됨 |

**배운 패턴:** 명령 끝에 `env.xxx=값`, `agent.xxx=값`, `presets=xxx`를 붙이면 **파이썬 코드를 고치지 않고** 설정을 바꿀 수 있어요.

---

## 5. 개념 정리

### 5-1. 계층형 정책 (ObstacleAvoidance)

```
ToF 센서 거리값 ─┐
목표 위치 ───────┼─▶ [상위 정책: 내비게이션] ─▶ 속도 명령 (vx, vy, ωz)
로봇 상태 ───────┘     입력 1343차원, 50Hz          │
                                                    ▼
                       [하위 정책: 걷기] ◀─ 관절 상태
                       입력 61차원         │
                                           ▼
                                   관절 목표 각도 14개 ─▶ BAM 서보 모델 ─▶ Newton 물리
```

- 하위 걷기 정책은 Velocity 태스크에서 이미 학습된 것을 **그대로 가져다 쓰고**, 상위 정책만 새로 학습해요.
- 그래서 걷기 정책 파일을 잘못 넣으면 61 vs 1343 크기 불일치 에러가 나요.

### 5-2. backlash와 sim-to-real

- **backlash(기어 유격)**: 서보 출력축이 방향을 바꿀 때 기어 사이 틈만큼(MicroDuck은 ±1°) 헛도는 현상이에요.
- 유격 없이 학습한 정책은 실제 로봇에서 비틀거리기 쉬워요. 시뮬레이션에 유격을 넣어 학습하면 실물과의 차이(sim-to-real gap)가 줄어요.
- `presets=backlash`는 USD를 `microduck_walk_backlash.usd`로 바꿔요. 각 서보 뒤에 `passive_<관절>_backlash`라는 수동 관절을 직렬로 붙인 모델이에요.

### 5-3. PhysX PD 드라이브 vs BAM 서보 모델

| | PhysX PD 드라이브 (Isaac Sim) | BAM 서보 모델 (Isaac Lab Newton) |
|---|---|---|
| 토크 계산 | τ = k(θ목표 − θ) − c·ω | 전압 → 전류 → 토크, 마찰·지연·배터리 강하 포함 |
| 파라미터 | stiffness, damping, maxForce | kt, 저항, 마찰 계수, kp_fw=200, vin=7.4V, 지연 3~6스텝 |
| USD 저장 위치 | `drive:angular:physics:*` | `NewtonActuator` prim의 `newton:*` |
| 용도 | 자세 유지, 간단한 제어 | 실물과 비슷한 정책 학습 |

---

## 6. Isaac Sim / Isaac Lab에서 해 보기 (실습 제안)

### 실습 1. 사전학습 정책 갤러리 투어 (난이도 하)
4-3 표의 다섯 동작을 하나씩 재생해 보고, 각각 어떤 보상을 줬을지 추측해 보기.

### 실습 2. backlash 교차 실험 (난이도 하) ⭐
유격 **없이** 학습한 정책을 유격이 **있는** 환경에서 돌려 보기.

🖥️ 호스트 `leo@LEO-PC:~/IsaacLab$`

```bash
uv run isaaclab play --task IsaacContrib-Velocity-Flat-MicroDuck --rl_library rsl_rl --viz newton_gl --num_envs 16 presets=backlash --checkpoint https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/IsaacLab/PretrainedCheckpoints/rsl_rl/IsaacContrib-Velocity-Flat-MicroDuck_newtonmjwarp_none_rsl_rl.pt
```

관찰 포인트: 발이 미끄러지는지, 몸통이 흔들리는지, 넘어지는 로봇 수가 늘어나는지.

### 실습 3. Isaac Sim에서 관절 하나씩 움직여 보기 (난이도 하, GUI)
1. 🖱️ 3-3에서 만든 `microduck_scene.usda`를 열고 Play
2. Stage에서 `/World/microduck/Geometry/upper_leg_left/left_hip_pitch` 선택
3. Property → Drive → Target Position을 −26.2 → −45로 바꾸기
4. 다리가 들리면서 무게중심이 바뀌는지, 넘어지는지 관찰하기

목 관절(`neck_pitch`)의 Target Position을 20 → −30으로 바꾸면 고개를 숙여요.

### 실습 4. 평지 걷기 직접 학습 (난이도 중)

🖥️ 호스트 `leo@LEO-PC:~/IsaacLab$`

```bash
uv run isaaclab train --task IsaacContrib-Velocity-Flat-MicroDuck --rl_library rsl_rl --agent rsl_rl_with_symmetry_cfg_entry_point --num_envs 1024 --viz none
```

학습 곡선은 **새 호스트 터미널**에서:

```bash
cd ~/IsaacLab && uvx tensorboard --logdir logs/rsl_rl
```

브라우저에서 `http://localhost:6006`을 열어요. 반복 횟수 옵션은 `uv run isaaclab train --help`로 확인해요.

### 실습 5. 보상 하나 끄고 학습하기 (난이도 중)
보상 항목 이름 찾기:

```bash
grep -rn "RewTerm" source/isaaclab_tasks/isaaclab_tasks/contrib/microduck/
```

실습 4 명령 끝에 `env.rewards.<항목이름>.weight=0`을 붙여 학습하고, 걸음걸이가 어떻게 달라지는지 비교해요.

### 실습 6. ObstacleAvoidance의 "다리" 바꿔 끼우기 (난이도 중)
1. Rough backlash 정책을 play한 뒤 Ctrl+C로 종료해서 `exported/policy.pt`를 만들기
2. 그 파일을 `~/IsaacLab/microduck_walker/policy_rough_backlash.pt`로 복사
3. ObstacleAvoidance 명령의 `policy_path=`를 그 파일로 바꿔 실행
→ 상위 정책은 그대로인데 걷는 방식만 바뀌는 계층형 정책 구조를 확인해요.

### 실습 7. MicroDuck의 방 꾸미기 (난이도 중, GUI)
`microduck_scene.usda`에 `~/IsaacLab/assets/simready/` 아래의 상자·쓰레기통·협탁 USD를 끌어다 놓고, 로봇이 부딪혔을 때 어떻게 되는지 보기. Day 05의 OmniGraph Articulation Controller로 목을 사인파로 흔들어 보기.

### 실습 8. sim-to-sim 검증 (난이도 상, 도전)
Isaac Lab에서 내보낸 `policy.pt`를 `~/microduck_rl`의 MuJoCo 모델에서 돌려 보기. 관측값 순서, 관절 순서(USD는 오른쪽 다리가 먼저 나오므로 `preserve_order=True` 주의), 제어 주기 0.02s를 똑같이 맞춰야 해요.

---

## 7. 참고 자료
- Isaac Lab – Training MicroDuck (main 문서)
- `IsaacLab/source/isaaclab_assets/isaaclab_assets/robots/microduck.py` (서 있는 자세, BAM 설정)
- `IsaacLab` 브랜치 `exp/microduck` (BallKick, StandUp, ObstacleAvoidance 등)
- `pollen-robotics/microduck_rl` (MuJoCo 원본, MJCF)
- Hugging Face `nvidia/simready-assets` (장애물 모델)
