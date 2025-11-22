# pyaudioop.py - 더미 모듈 (실제 오디오 처리 안 함)

def lin2lin(fragment, width, newwidth):
    # 형식 변환 요청이 와도 그냥 원본 반환
    return fragment

def ratecv(fragment, width, channels, inrate, outrate, state, weightA=1, weightB=0):
    # 샘플레이트 변환 요청이 와도 그냥 원본 반환
    return fragment, None

# pydub에서 audioop의 다른 함수들을 필요로 할 수 있지만
# Gradio에서 기본 UI만 쓸 때는 대부분 이 경로를 타지 않음.
