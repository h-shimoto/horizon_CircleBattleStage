import React, { useState } from "react";

interface PostFormProps {
  currentUserId: string; // 共通UIから「今選んでいるユーザーID」を受け取る想定
  onPostSuccess?: () => void; // 投稿後に候補画面へ移動したいとき用
}

export const PostForm: React.FC<PostFormProps> = ({ currentUserId, onPostSuccess }) => {
  const [text, setText] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim() || isSubmitting) return;

    setIsSubmitting(true);
    setError(null);
    setSuccessMessage(null);

    try {
      // 【仮動作】あとでここをけいじのFastAPI（POST /posts）に置き換える
      console.log("APIへ送信するデータ:", { user_id: currentUserId, text });
      await new Promise((resolve) => setTimeout(resolve, 600)); // 通信中の待ち時間を再現

      setText("");
      setSuccessMessage("つぶやきを投稿しました！候補を探しています...");
      if (onPostSuccess) onPostSuccess();
    } catch (err) {
      setError("投稿に失敗しました。通信状況を確認してもう一度お試しください。");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div style={{ maxWidth: "600px", margin: "0 auto", padding: "20px" }}>
      <h2 style={{ fontSize: "1.25rem", marginBottom: "8px" }}>興味・関心をつぶやく</h2>
      <p style={{ color: "#666", fontSize: "0.9rem", marginBottom: "16px" }}>
        やってみたい技術や作りたいものを書くと、興味が合いそうな部員が見つかります。
      </p>

      <form onSubmit={handleSubmit}>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="例：Fletで部室の予約botを作りたい"
          rows={4}
          disabled={isSubmitting}
          style={{
            width: "100%",
            padding: "12px",
            borderRadius: "8px",
            border: "1px solid #ccc",
            fontSize: "1rem",
            boxSizing: "border-box",
          }}
        />

        {/* エラー表示 */}
        {error && (
          <p style={{ color: "#d32f2f", fontSize: "0.9rem", marginTop: "8px" }}>
            ⚠️ {error}
          </p>
        )}

        {/* 投稿完了メッセージ */}
        {successMessage && (
          <p style={{ color: "#2e7d32", fontSize: "0.9rem", marginTop: "8px" }}>
            ✅ {successMessage}
          </p>
        )}

        <div style={{ marginTop: "12px", textAlign: "right" }}>
          <button
            type="submit"
            disabled={!text.trim() || isSubmitting}
            style={{
              padding: "10px 24px",
              borderRadius: "8px",
              border: "none",
              backgroundColor: !text.trim() || isSubmitting ? "#ccc" : "#1d4ed8",
              color: "#fff",
              fontWeight: "bold",
              cursor: !text.trim() || isSubmitting ? "not-allowed" : "pointer",
            }}
          >
            {isSubmitting ? "投稿中..." : "投稿する"}
          </button>
        </div>
      </form>
    </div>
  );
};