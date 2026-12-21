import { useParams } from 'react-router-dom'
import ErrorMessage from '../components/ErrorMessage.jsx'
import FollowButton from '../components/FollowButton.jsx'
import Loading from '../components/Loading.jsx'
import NotFoundMessage from '../components/NotFoundMessage.jsx'
import PostList from '../components/PostList.jsx'
import { useAuth } from '../context/authContext.js'
import { useApiGet } from '../hooks/useApiGet.js'
import { formatMonthYear } from '../utils/format.js'

function ProfilePage() {
  const { username } = useParams()
  const { user, loading: authLoading } = useAuth()
  const {
    data: profile,
    loading,
    notFound,
    failed,
    retry,
    setData,
  } = useApiGet(`/api/users/${encodeURIComponent(username)}/`)

  // The button tells us the server's answer, and we update the profile.
  function handleFollowChange(data) {
    setData((current) => ({
      ...current,
      is_following: data.following,
      followers_count: data.followers_count,
    }))
  }

  if (loading) {
    return <Loading label="Loading profile..." />
  }

  if (notFound) {
    return (
      <NotFoundMessage title="User not found">
        There is no user with this name.
      </NotFoundMessage>
    )
  }

  if (failed) {
    return (
      <ErrorMessage
        message="Could not load this profile. Check your connection and try again."
        onRetry={retry}
      />
    )
  }

  return (
    <>
      <section className="card profile-header">
        <h1>{profile.username}</h1>
        {profile.bio && <p className="post-content">{profile.bio}</p>}
        <p className="page-note">Joined {formatMonthYear(profile.date_joined)}</p>
        <p className="profile-stats">
          <span>
            <strong>{profile.posts_count}</strong>{' '}
            {profile.posts_count === 1 ? 'post' : 'posts'}
          </span>
          <span>
            <strong>{profile.followers_count}</strong>{' '}
            {profile.followers_count === 1 ? 'follower' : 'followers'}
          </span>
          <span>
            <strong>{profile.following_count}</strong> following
          </span>
        </p>
        {!authLoading && (!user || user.id !== profile.id) && (
          <div className="profile-actions">
            <FollowButton
              username={profile.username}
              following={profile.is_following}
              onChange={handleFollowChange}
            />
          </div>
        )}
      </section>

      <h2>Posts by {profile.username}</h2>
      <PostList
        key={profile.username}
        path={`/api/users/${encodeURIComponent(profile.username)}/posts/`}
        emptyTitle="No posts yet"
        emptyMessage="This author has not written any posts yet."
      />
    </>
  )
}

export default ProfilePage