import { PostForm } from "./components/PostForm";
import { CandidateList } from "./components/CandidateList";

function App() {
  return (
    <div style={{ backgroundColor: "#f3f4f6", minHeight: "100vh", padding: "20px", color: "#111827" }}>
      <PostForm currentUserId="demo_user_1" />
      <hr style={{ margin: "32px 0", borderColor: "#ddd" }} />
      <CandidateList currentUserId="demo_user_1" />
    </div>
  );
}

export default App;