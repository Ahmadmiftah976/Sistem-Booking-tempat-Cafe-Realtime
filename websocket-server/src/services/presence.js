export class PresenceService {
  #connections = new Map();
  #branches = new Map();

  connect(socketId, userId) {
    this.#connections.set(socketId, { userId, branches: new Set() });
  }

  join(socketId, branchId) {
    const connection = this.#connections.get(socketId);
    if (!connection || connection.branches.has(branchId)) return false;
    connection.branches.add(branchId);
    if (!this.#branches.has(branchId)) this.#branches.set(branchId, new Map());
    this.#branches.get(branchId).set(socketId, connection.userId);
    return true;
  }

  leave(socketId, branchId) {
    const connection = this.#connections.get(socketId);
    if (!connection?.branches.delete(branchId)) return false;
    const members = this.#branches.get(branchId);
    members?.delete(socketId);
    if (members?.size === 0) this.#branches.delete(branchId);
    return true;
  }

  disconnect(socketId) {
    const connection = this.#connections.get(socketId);
    if (!connection) return [];
    const branches = [...connection.branches];
    for (const branchId of branches) this.leave(socketId, branchId);
    this.#connections.delete(socketId);
    return branches;
  }

  branchesFor(socketId) {
    return [...(this.#connections.get(socketId)?.branches ?? [])];
  }

  globalCounts() {
    const users = new Set([...this.#connections.values()].map(({ userId }) => userId));
    return { active_connections: this.#connections.size, unique_online_users: users.size };
  }

  branchCounts(branchId) {
    const members = this.#branches.get(branchId) ?? new Map();
    return {
      active_connections: members.size,
      unique_online_users: new Set(members.values()).size,
    };
  }
}
