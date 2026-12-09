export function displayName(user) {
  return user?.nickname?.trim() || user?.username || ''
}
