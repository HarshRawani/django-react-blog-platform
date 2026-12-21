import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import PostList from '../components/PostList.jsx'
import { formatMonthYear } from '../utils/format.js'
import FollowButton from '../components/FollowButton.jsx'
import { useAuth } from '../context/authContext.js'

function ProfilePage() {
  const { username } = useParams()
  const { user, loading: authLoading } = useAuth()
  // We remember which username the answer belongs to.
  const [result, setResult] = useState({ username: null, profile: null, problem: null })

  useEffect(() => {
    let cancelled = false

    api
      .get(`/api/users/${encodeURIComponent(username)}/`)
      .then((profile) => {
        if (!cancelled) {
          setResult({ username, profile, problem: null })
        }
      })
      .catch((err) => {
        if (!cancelled) {
          const notFound = err instanceof ApiError && err.status === 404
          setResult({
            username,
            profile: null,
            problem: notFound ? 'notfound' : 'error',
          })
        }
      })

    return () => {
      cancelled = true
    }
  }, [username])

  // The button tells us the server's answer, and we update the profile.
  function handleFollowChange(data) {
    setResult((current) => ({
      ...current,
      profile: {
        ...current.profile,
        is_following: data.following,
        followers_count: data.followers_count,
      },
    }))
  }

  if (result.username !== username) {
    return <p>Loading...</p>
  }

  if (result.problem === 'notfound') {
    return (
      <>
        <h1>User not found</h1>
        <p>
          There is no user with this name. <Link to="/">Go home</Link>
        </p>
      </>
    )
  }

  if (result.problem === 'error') {
    return (
      <p className="error-message" role="alert">
        Could not load this profile. Please try again.
      </p>
    )
  }

  const { profile } = result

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