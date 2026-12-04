#!/usr/bin/env python3
"""USDCraft v2 (arXiv:2612.03411) 안정성 규칙 계산기 — 학습용 재현 스크립트.

논문 3.3절 / 부록 표 10·11의 식을 그대로 옮겨, 숫자를 넣어 보며 이해하기 위한 코드입니다.
외부 패키지 없이 표준 파이썬만 사용합니다 (Ubuntu 24.04 기본 python3 로 실행 가능).

실행 (호스트 터미널):
    python3 papers/code/usdcraft_v2_stability_calc.py

주의: 재료 값(E, 밀도 등)은 설명을 위한 '대략적인 예시 값'이며 논문에 나온 값이 아닙니다.
"""
import math

G = 9.81            # 중력가속도 [m/s^2]
DT = 1.0 / 120.0    # 논문이 사용한 시뮬레이션 time step [s]


# ---------------------------------------------------------------- Rod (1D 막대: 케이블, 끈)
def rod_rules(name, E, r, lam, length):
    """E: 영률[Pa], r: 반지름[m], lam: 단위 길이당 질량[kg/m], length: 전체 길이[m]"""
    EI = E * math.pi * r**4 / 4.0                 # 굽힘 강성 EI = E*pi*r^4/4
    Lg = (EI / (lam * G)) ** (1.0 / 3.0)          # 중력 굽힘 길이 (EI / lambda g)^(1/3)
    l_raw = 0.5 * Lg                              # 세그먼트 길이 = 굽힘 길이의 절반
    l = min(max(l_raw, 4 * r), 25 * r)            # 4r ~ 25r 로 제한 (표 9)
    n = max(6, min(64, round(length / l)))        # 세그먼트 수 6 ~ 64
    l = length / n
    k = EI / l                                    # 관절 굽힘 스프링 강성 k = EI/l
    a_min = 4 * k * DT**2                         # 식(1): a >= 4 k dt^2

    # armature 없이 '링크 관성만' 있을 때의 관절 모드 (캡슐을 끝점 기준 막대로 근사)
    m_seg = lam * l
    I_link = m_seg * l**2 / 3.0
    pi_no_arm = DT * math.sqrt(k / I_link)        # Pi_omega = dt*sqrt(k/I)
    pi_with_arm = DT * math.sqrt(k / (I_link + a_min))

    print(f"[Rod] {name}")
    print(f"  EI = {EI:.3e} N*m^2,  중력 굽힘 길이 = {Lg*100:.1f} cm")
    print(f"  세그먼트: {n}개 x {l*100:.2f} cm  (계산값 {l_raw*100:.1f} cm → 4r~25r 제한)")
    print(f"  관절 강성 k = EI/l = {k:.3e} N*m/rad   (피팅 쪽 끝 관절은 2EI/l = {2*k:.3e})")
    print(f"  링크 관성만: Pi_omega = {pi_no_arm:.2f}  → {'불안정(>0.5)' if pi_no_arm > 0.5 else '안정'}")
    print(f"  armature a = 4k*dt^2 = {a_min:.3e} kg*m^2 추가 → Pi_omega = {pi_with_arm:.2f}  (<= 0.5 이면 OK)")
    print()


# ---------------------------------------------------------------- Shell (2D 면: 천, 얇은 벽)
def shell_rules(name, E, t, nu, rho, L, standing_height=None):
    """E: 영률[Pa], t: 두께[m], nu: 푸아송비, rho: 밀도[kg/m^3], L: 가장 긴 치수[m]"""
    rhoA = rho * t                                # 면밀도 [kg/m^2]
    D = E * t**3 / (12 * (1 - nu**2))             # 판 굽힘 강성 D
    Lb = (D / (rhoA * G)) ** (1.0 / 3.0)          # 식(2): 굽힘 길이 L_b
    Pi_b = Lb / L
    iters = 128 if Pi_b >= 0.3 else 16            # 표 10: 자립 벽이면 128회 반복
    print(f"[Shell] {name}")
    print(f"  면밀도 = {rhoA:.3f} kg/m^2,  D = {D:.3e} N*m,  L_b = {Lb*100:.2f} cm")
    print(f"  Pi_b = L_b/L = {Pi_b:.3f}  → {'자립형 쉘(self-supporting)' if Pi_b >= 0.3 else '늘어지는 천(draping)'}"
          f" → solver iterations = {iters}")
    if standing_height is not None:
        Pi_c = standing_height / Lb               # 3.4절: H_c / L_b > 10 이면 경고
        flag = "⚠ 경고: 세워 둔 채 시작하면 무너져 뭉침 → '바닥에 눕히거나 붙잡아라'" if Pi_c > 10 else "OK"
        print(f"  [검증] 지지 없이 {standing_height*100:.0f} cm 높이로 세움: H_c/L_b = {Pi_c:.1f} → {flag}")
    print()


if __name__ == "__main__":
    print(f"time step dt = {DT:.5f} s (1/120)\n")
    # 예시 1: USB 케이블 (반지름 2 mm, PVC 피복 유효 영률 50 MPa 가정, 20 g/m, 1 m)
    rod_rules("USB 케이블", E=50e6, r=0.002, lam=0.02, length=1.0)
    # 예시 2: 운동화 끈 (반지름 1.5 mm, 유효 영률 5 MPa 가정, 3 g/m, 0.9 m)
    rod_rules("신발 끈", E=5e6, r=0.0015, lam=0.003, length=0.9)
    # 예시 3: 마요네즈 스퀴즈 병 벽 (LDPE 200 MPa, 0.6 mm, 높이 20 cm)
    shell_rules("스퀴즈 병 벽", E=200e6, t=0.0006, nu=0.45, rho=950, L=0.20)
    # 예시 4: 면 수건 (유효 영률 0.5 MPa, 1 mm, 면밀도 0.4 kg/m^2 → rho=400, 50 cm), 30 cm로 세워 둔 경우
    shell_rules("면 수건", E=0.5e6, t=0.001, nu=0.3, rho=400, L=0.50, standing_height=0.30)
