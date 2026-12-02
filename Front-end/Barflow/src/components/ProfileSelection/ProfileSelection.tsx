import { useEffect, useState } from 'react'
import { getRecentUsers, type RecentUser } from '../../services/auth'
import './ProfileSelection.css'

// this is the type ProfileSelectionProps
// it initializes the props for the ProfileSelection component to void

type ProfileSelectionProps = {
  onSelectProfile: (email: string) => void
}

export default function ProfileSelection({ onSelectProfile }: ProfileSelectionProps) {

// this const is a state that holds the profiles of the recent users
  const [profiles, setProfiles] = useState<RecentUser[]>([])
// this const is a state that holds the selected email of the user
  const [selectedEmail, setSelectedEmail] = useState('')
// this const is a state that holds the loading state of the component
  const [isLoading, setIsLoading] = useState(true)
// this const is a state that holds the error message of the component
  const [errorMessage, setErrorMessage] = useState('')
// this is the useeffect state
// it fetches the recent users from the server and sets the profiles state
  useEffect(() => {
// this const is a boolean that determines if the component is still to be loaded or not(in this case it is true by default)
    let isCurrent = true
// this function fetches the recent users from the server and sets the profiles state
    async function loadProfiles() {
      try {
        // this const is the result of the getRecentUsers(auth.ts) function which fetches the recent users from the server
        const recentUsers = await getRecentUsers()
        if (isCurrent) {
          setProfiles(recentUsers)
          if (recentUsers.length > 0) {
            setSelectedEmail(recentUsers[0].email)
            onSelectProfile(recentUsers[0].email)
          }
        }
      } catch (error) {
        if (isCurrent) {
          setErrorMessage(
            error instanceof Error ? error.message : 'Could not load recent profiles',
          )
        }
      } finally {
        if (isCurrent) {
          setIsLoading(false)
        }
      }
    }

    void loadProfiles()

    return () => {
      isCurrent = false
    }
  }, [onSelectProfile])

  return (
    <section className="profile-selection" aria-labelledby="profile-selection-title">
      <header className="profile-selection__header">
        <div className="profile-selection__brand">BARFLOW</div>
        <h1 id="profile-selection-title">
          Good evening.
          <br />
          Ready to work ?
        </h1>
        <p>
          Select your profile and log in to access the cash register.
        </p>
      </header>

      <div className="profile-selection__content">
        <div className="profile-selection__heading">
          <h2>Choose your profile</h2>
          <span>
            {isLoading
              ? 'Loading…'
              : `${profiles.length} recent ${profiles.length === 1 ? 'connection' : 'connections'}`}
          </span>
        </div>

        <div className="profile-selection__grid" role="radiogroup" aria-label="Choose a profile">
          {profiles.map((profile) => {
            const nameParts = profile.name.trim().split(/\s+/)
            const initials = nameParts.length > 1
              ? nameParts.slice(0, 2).map((part) => part[0]).join('').toUpperCase()
              : profile.name.slice(0, 2).toUpperCase()

            return (
              <button
                type="button"
                role="radio"
                aria-checked={selectedEmail === profile.email}
                className={`profile-selection__card${selectedEmail === profile.email ? ' profile-selection__card--selected' : ''}`}
                key={profile.email}
                onClick={() => {
                  setSelectedEmail(profile.email)
                  onSelectProfile(profile.email)
                }}
              >
                <span
                  className={`profile-selection__avatar${selectedEmail === profile.email ? ' profile-selection__avatar--selected' : ''}`}
                >
                  {initials}
                </span>
                <span className="profile-selection__info">
                  <strong>{profile.name}</strong>
                  <small>{profile.email}</small>
                </span>
                {selectedEmail === profile.email && (
                  <span className="profile-selection__check" aria-hidden="true">✓</span>
                )}
              </button>
            )
          })}
        </div>

        {isLoading && <p role="status">Loading recent profiles…</p>}
        {errorMessage && <p role="alert">{errorMessage}</p>}
        {!isLoading && !errorMessage && profiles.length === 0 && (
          <p>No recent profiles. Enter your email to log in.</p>
        )}

        {/* <button className="profile-selection__help" type="button">
          <img src="/src/assets/character.svg" alt="" aria-hidden="true" />
          <span>Is this you? Find your profile</span>
          <span className="profile-selection__arrow">›</span>
        </button> */}
      </div>

    </section>
  )
}
