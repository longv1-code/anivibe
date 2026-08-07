import AnimeCard from "./AnimeCard"

const AnimeGrid = ({ results, user, favorites, onFavoriteChange }) => {
    return (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {results.map((anime) => (
                // use AniList-shaped media; fall back to mal_url for keys
                <div key={anime.mal_url || anime.anilist_url || anime.id} className="h-full">
                    <AnimeCard 
                        {...anime} 
                        user={user}
                        isFavorite={favorites.some(f => f.anilist_id === anime.id)}
                        onFavoriteChange={onFavoriteChange}
                    /> 
                </div>
            ))}
        </div>
    )
}

export default AnimeGrid