import styles from './AnimeCard.module.css'
import { useState } from 'react'
import { addFavorite, removeFavorite } from '../services/favorites'
import { Heart } from 'lucide-react'
import { IconButton } from '@mui/material'
import { useNavigate } from 'react-router-dom'

const AnimeCard = ({ id, title, averageScore, score, mal_url, anilist_url, coverImage, type, episodes, status, genres = [], image, synopsis, description, studios, user, isFavorite, onFavoriteChange }) => {
    // support both AniList-shaped fields and legacy flattened fields
    const [favorited, setFavorited] = useState(isFavorite)
    const [popping, setPopping] = useState(false)
    const navigate = useNavigate()

    const displayTitle = typeof title === 'string' ? title : (title?.english || title?.romaji || title?.native)
    const displayImage = image || coverImage?.large || coverImage?.medium || coverImage?.extraLarge
    const displayScore = (typeof score !== 'undefined' && score !== null) ? score : (averageScore ? (Math.round(averageScore) / 10) : 'N/A')
    const displaySynopsis = synopsis || description || ''

    const handleFavorite = async (e) => {
        e.preventDefault() // stops the card's <a> link from firing
        if (!user) {
            navigate('/signin')
            return
        }

        if (favorited) {
            await removeFavorite(user.id, id)
            setFavorited(false)
            onFavoriteChange?.(id, false)
        } else {
            await addFavorite(user.id, {
                mal_url,
                anilist_url,
                anilist_id: id,
                title: displayTitle,
                image: displayImage,
                score: displayScore,
                genres,
                synopsis: displaySynopsis,
                studios,
                episodes,
                type,
                status
            })
            setFavorited(true)
            // trigger pop animation
            setPopping(true)
            setTimeout(() => setPopping(false), 420)
            onFavoriteChange?.(id, true)
        }
    }

    return (
        <a href={mal_url || anilist_url} target="_blank" rel="noreferrer" className={styles.card} aria-label={`Open ${displayTitle} on MyAnimeList`}>
            {/* Image with title overlay */}
            <div className={styles.imageWrapper}>
                <img src={displayImage} alt={displayTitle} className={styles.image} />
                <div className={styles.imageOverlay}>
                    <p className={styles.title}>{displayTitle}</p>
                    <p className={styles.studio}>
                        {studios?.length > 0 ? studios.join(", ") : "Unknown Studio"}
                    </p>
                </div>
            </div>

            {/* Content below image */}
            <div className={styles.content}>
                {/* Rating + Heart side by side */}
                <div className='flex justify-between items-center'>
                    <div className={styles.rating}>
                        ★ {displayScore}
                        <span className={styles.ratingLabel}>score</span>
                    </div>
                    <IconButton
                        onClick={handleFavorite}
                        aria-label={favorited ? 'Remove favorite' : 'Add favorite'}
                        sx={{ padding: '4px' }}
                    >
                        <Heart 
                            size={18}
                            className={`${favorited ? styles.heartFilled : styles.heart} ${popping ? styles.heartPop : ''}`}
                            fill={favorited ? 'currentColor' : 'none'}
                            stroke="currentColor"
                        />
                    </IconButton>
                </div>

                {/* Type, Episodes, Status */}
                <div className={styles.meta}>
                    {type && <span className={styles.metaTag}>{type}</span>}
                    {episodes 
                        ? <span className={styles.metaTag}>{episodes} eps</span>
                        : <span className={styles.metaTag}>? eps</span>
                    }
                    {status && <span className={styles.metaTag}>{status}</span>}
                </div>

                {/* Synopsis */}
                <p className={styles.synopsis}>{displaySynopsis}</p>

                {/* Genres */}
                <div className={styles.genres}>
                    {genres.slice(0, 3).map((genre) => ( // used map() to apply span on each genre array element
                        <span key={genre} className={styles.genre}>{genre}</span> // span to show inline side by side text
                    ))}
                </div>
            </div>
        </a>
    )
}

export default AnimeCard