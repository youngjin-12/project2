import os
os.environ["MPLBACKEND"] = "Agg"  # matplotlib backend override
import sys
import smtplib
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from pymongo import MongoClient
from datetime import datetime, timedelta
from matplotlib import pyplot as plt
from email.mime.text import MIMEText
from email.mime.image import MIMEImage

# ✅ 콘솔 출력 UTF-8 강제 설정 (Windows cp949 오류 방지)
sys.stdout.reconfigure(encoding='utf-8')

# 🔐 .env 경로 명시적으로 설정
env_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=env_path)
gmail_user = os.getenv("GMAIL_USER")
gmail_password = os.getenv("GMAIL_APP_PASSWORD")

print("이메일 주소:", gmail_user)
print("앱 비밀번호 시작:", gmail_password[:4] + "..." if gmail_password else "None")

# MongoDB 연결
client = MongoClient("mongodb+srv://team9:1q2w3e4r!@6th-team9-2nd-db.global.mongocluster.cosmos.azure.com/?tls=true&authMechanism=SCRAM-SHA-256&retrywrites=false&maxIdleTimeMS=120000")
db = client["6a013"]
collection = db["chat_logs"]

# ✅ interval 기반 성과 분석 (최종 완성본)
def generate_monthly_report(user_id):
    all_docs = list(collection.find({"user_id": user_id}))
    
    # 모든 문서에 대해 "question" 필드가 없으면 기본값 "질문 없음"을 설정
    for d in all_docs:
        if not d.get("question"):
            d["question"] = "질문 없음"
    
    docs = all_docs  # 이제 모든 문서를 대상으로 함
    
    print(f"📦 총 문서 개수 (user_id={user_id}): {len(all_docs)}")
    print(f"🧪 문서 수 (question 기본값 포함): {len(docs)}")
    
    total = len(docs)
    if total == 0:
        print("❌ 문서가 없습니다.")
        return {
            "total": 0,
            "success_rate": 0,
            "avg_interval": 0,
            "most_wrong": None,
            "easy_to_forget": []
        }
    
    # 성공률: interval이 3 이상이면 기억한 것으로 간주
    correct = sum(1 for d in docs if d.get("interval", 0) >= 3)
    success_rate = (correct / total * 100)
    
    # 평균 복습 간격 계산
    avg_interval = sum(d.get("interval", 1) for d in docs) / total

    # 틀린 문제 추정: interval이 1 이하인 경우
    error_counter = {}
    for d in docs:
        if d.get("interval", 0) <= 1:
            q = d.get("question", "알 수 없음")
            error_counter[q] = error_counter.get(q, 0) + 1

    most_wrong = max(error_counter, key=error_counter.get) if error_counter else None
    easy_to_forget = sorted(error_counter.items(), key=lambda x: -x[1])[:5]

    result = {
        "total": total,
        "success_rate": round(success_rate, 1),
        "avg_interval": round(avg_interval, 1),
        "most_wrong": most_wrong,
        "easy_to_forget": [x[0] for x in easy_to_forget]
    }
    
    print("📤 리포트 계산 결과:", result)
    return result

def generate_report_chart(success_rate, avg_interval):
    import matplotlib
    import matplotlib.pyplot as plt

    # ✅ 한글 폰트 설정
    plt.rcParams['font.family'] = 'Malgun Gothic'  # Windows
    # plt.rcParams['font.family'] = 'AppleGothic'  # macOS
    plt.rcParams['axes.unicode_minus'] = False

    labels = ['복습 성공률', '평균 간격 (일)']
    values = [success_rate, avg_interval]

    fig, ax = plt.subplots()
    ax.bar(labels, values, width=0.4)
    ax.set_ylim(0, 100)
    ax.set_title("4월 학습 리포트 요약")

    output_path = "report_chart.png"
    plt.savefig(output_path)
    plt.close()
    return output_path


def send_report_email(user_email, report, chart_path):
    html = f"""
<html><body>
    <h2>4월 학습 리포트</h2>
    <ul>
        <li>총 학습 항목: {report['total']}개</li>
        <li>평균 복습 간격: {report['avg_interval']}일</li>
        <li>복습 성공률: {report['success_rate']}%</li>
        <li>가장 많이 틀린 문제: {report['most_wrong'] or '없음'}</li>
        <li>잊기 쉬운 문제 Top 5:
            <ul>{''.join(f"<li>{q}</li>" for q in report['easy_to_forget'])}</ul>
        </li>
    </ul>
    <img src="cid:chart_image" alt="학습 그래프" />
    <p>계속해서 좋은 학습 이어가세요!</p>
</body></html>
"""
    msg = MIMEMultipart("related")
    msg["Subject"] = "[Team9 Study] 4월 학습 리포트"
    msg["From"] = gmail_user
    msg["To"] = user_email

    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText("HTML을 지원하지 않는 메일입니다.", "plain"))
    alt.attach(MIMEText(html, "html"))
    msg.attach(alt)

    with open(chart_path, "rb") as img:
        img_data = MIMEImage(img.read())
        img_data.add_header("Content-ID", "<chart_image>")
        msg.attach(img_data)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_user, gmail_password)
        server.send_message(msg)

    print("✅ 이메일 전송 완료!")

# 실행 예시
if __name__ == "__main__":
    user_id = "6a014"
    user_email = "youngjink74@gmail.com"
    report = generate_monthly_report(user_id)
    print("최종 리포트:", report)
    chart_path = generate_report_chart(report["success_rate"], report["avg_interval"])
    send_report_email(user_email, report, chart_path)
