import React, { useState } from "react";
import { type Candidate, MOCK_CANDIDATES } from "../types/mockData";

interface CandidateListProps {
  currentUserId: string;
}

export const CandidateList: React.FC<CandidateListProps> = ({ currentUserId }) => {
  // 仮データを初期値としてセット
  const [candidates, setCandidates] = useState<Candidate[]>(MOCK_CANDIDATES);
  // 連打防止用：処理中の候補IDを記録
  const [processingId, setProcessingId] = useState<string | null>(null);

  const handleAction = async (targetUserId: string, action: "like" | "pass") => {
    if (processingId) return; // 連打防止
    setProcessingId(targetUserId);

    try {
      // 【仮動作】あとでここをけいじのFastAPI（POST /likes）に置き換える
      console.log("返事APIへ送信:", {
        from_user_id: currentUserId,
        to_user_id: targetUserId,
        action: action, // "like"（話してみたい） | "pass"（今回はパス）
      });
      await new Promise((resolve) => setTimeout(resolve, 300));

      // どちらを押しても候補画面から消す
      setCandidates((prev) => prev.filter((c) => c.userId !== targetUserId));
    } catch (err) {
      alert("送信に失敗しました。もう一度お試しください。");
    } finally {
      setProcessingId(null);
    }
  };

  // 候補が0人のときの表示
  if (candidates.length === 0) {
    return (
      <div style={{ maxWidth: "600px", margin: "40px auto", textAlign: "center", color: "#666" }}>
        <p style={{ fontSize: "1.1rem", fontWeight: "bold" }}>現在、表示できる候補がいません</p>
        <p style={{ fontSize: "0.9rem", marginTop: "8px" }}>
          新しい興味をつぶやくか、他の部員の投稿をお待ちください。
        </p>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: "600px", margin: "0 auto", padding: "20px" }}>
      <h2 style={{ fontSize: "1.25rem", marginBottom: "16px" }}>
        興味が合いそうな人（{candidates.length}人）
      </h2>

      <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
        {candidates.map((candidate) => {
          const isProcessing = processingId === candidate.userId;

          return (
            <div
              key={candidate.candidateId}
              style={{
                border: "1px solid #e5e7eb",
                borderRadius: "12px",
                padding: "16px",
                backgroundColor: "#fff",
                boxShadow: "0 2px 4px rgba(0,0,0,0.04)",
              }}
            >
              {/* 名前・学年 */}
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                <span style={{ fontWeight: "bold", fontSize: "1.1rem" }}>
                  {candidate.name} <span style={{ fontSize: "0.85rem", color: "#666", fontWeight: "normal" }}>（{candidate.grade}）</span>
                </span>
                <span style={{ fontSize: "0.8rem", color: "#888" }}>{candidate.postedAt}</span>
              </div>

              {/* 共通のタグ（共通のタグがあるときだけ表示し、0個のときは表示しない） */}
              {candidate.commonTags.length > 0 && (
                <div style={{ display: "flex", flexWrap: "wrap", gap: "6px", marginBottom: "12px" }}>
                  {candidate.commonTags.map((tag) => (
                    <span
                      key={tag}
                      style={{
                        backgroundColor: "#dbeafe",
                        color: "#1e40af",
                        fontSize: "0.75rem",
                        padding: "3px 10px",
                        borderRadius: "999px",
                        fontWeight: "bold",
                      }}
                    >
                      #{tag}
                    </span>
                  ))}
                </div>
              )}

              {/* 相手のつぶやき */}
              <p
                style={{
                  backgroundColor: "#f9fafb",
                  padding: "12px",
                  borderRadius: "8px",
                  fontSize: "0.95rem",
                  lineHeight: "1.5",
                  marginBottom: "16px",
                }}
              >
                {candidate.postText}
              </p>

              {/* 返事ボタン（「話してみたい」「今回はパス」） */}
              <div style={{ display: "flex", gap: "12px", justifyContent: "flex-end" }}>
                <button
                  onClick={() => handleAction(candidate.userId, "pass")}
                  disabled={isProcessing}
                  style={{
                    padding: "8px 16px",
                    borderRadius: "8px",
                    border: "1px solid #d1d5db",
                    backgroundColor: "#fff",
                    color: "#4b5563",
                    cursor: isProcessing ? "not-allowed" : "pointer",
                  }}
                >
                  今回はパス
                </button>
                <button
                  onClick={() => handleAction(candidate.userId, "like")}
                  disabled={isProcessing}
                  style={{
                    padding: "8px 18px",
                    borderRadius: "8px",
                    border: "none",
                    backgroundColor: "#2563eb",
                    color: "#fff",
                    fontWeight: "bold",
                    cursor: isProcessing ? "not-allowed" : "pointer",
                  }}
                >
                  話してみたい
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};