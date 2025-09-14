import React, { useState, useEffect } from "react";
import axios from "axios";

function Dashboard() {
  const [tasks, setTasks] = useState([]);
  const [newTask, setNewTask] = useState("");

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    const res = await axios.get("http://localhost:8000/api/tasks/");
    setTasks(res.data);
  };

  const addTask = async () => {
    await axios.post("http://localhost:8000/api/tasks/add/", { name: newTask });
    setNewTask("");
    fetchTasks();
  };

  const toggleTask = async (id) => {
    await axios.patch(`http://localhost:8000/api/tasks/toggle/${id}/`);
    fetchTasks();
  };

  return (
    <div>
      <input 
        type="text" 
        value={newTask} 
        onChange={(e) => setNewTask(e.target.value)} 
      />
      <button onClick={addTask}>Add Task</button>

      <ul>
        {tasks.map(task => (
          <li key={task.id}>
            <span style={{ textDecoration: task.status ? "line-through" : "none" }}>
              {task.name}
            </span>
            <button onClick={() => toggleTask(task.id)}>Toggle</button>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default Dashboard;
